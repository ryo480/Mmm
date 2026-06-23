import os
import time
import asyncio
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from pytgcalls.types import MediaStream
from files import config
from files.utils import play_next, check_disabled

def get_player_buttons(chat_id):
    buttons = [
        [
            InlineKeyboardButton(" إيقاف مؤقت", callback_data=f"pause_{chat_id}"),
            InlineKeyboardButton("️ اكتمال", callback_data=f"resume_{chat_id}"),
            InlineKeyboardButton(" تخطي", callback_data=f"skip_{chat_id}")
        ],
        [InlineKeyboardButton("إغلاق", callback_data=f"stop_{chat_id}")]
    ]
    return InlineKeyboardMarkup(buttons)

async def edit_player_message(client, chat_id, text, buttons=None):
   
    if chat_id not in config.player_messages:
        return
    try:
        if buttons is None:
            buttons = get_player_buttons(chat_id)
        await client.edit_message_text(
            chat_id,
            config.player_messages[chat_id],
            text,
            reply_markup=buttons
        )
    except Exception as e:
        print(f"Error editing player message: {e}")

@Client.on_message(filters.command(["إيقاف", "ايقاف", "اسكت"], prefixes=["", "/", "!"]) & filters.group)
async def stop_command(client, message):
    if await check_disabled(client, message): return
    chat_id = message.chat.id
   
    await stop_player(client, chat_id, message.from_user.mention)
    await message.reply(f" تم الإيقاف بواسطة {message.from_user.mention}")

@Client.on_message(filters.command(["تخطي"], prefixes=["", "/", "!"]) & filters.group)
async def skip_cmd(client, message):
    if await check_disabled(client, message): return
    chat_id = message.chat.id
  
    await skip_player(client, chat_id, message.from_user.mention)
    await message.reply(f" تم التخطي بواسطة {message.from_user.mention}")

@Client.on_message(filters.command(["وقف", "كمل"], prefixes=["", "/", "!"]) & filters.group)
async def pause_resume_cmds(client, message):
    if await check_disabled(client, message): return
    chat_id = message.chat.id
    cmd = message.command[0]
    if cmd == "وقف":
        await pause_player(client, chat_id, message.from_user.mention)
        await message.reply(f" تم الإيقاف المؤقت بواسطة {message.from_user.mention}")
    elif cmd == "كمل":
        await resume_player(client, chat_id, message.from_user.mention)
        await message.reply(f"️ تم الاستئناف بواسطة {message.from_user.mention}")

@Client.on_callback_query(filters.regex(r"^pause_(\d+)$"))
async def pause_callback(client, callback_query):
    chat_id = int(callback_query.matches[0].group(1))
    await callback_query.answer()
    if not config.is_playing_now.get(chat_id):
        return await callback_query.edit_message_text("⚠️ لا يوجد تشغيل حالياً.")
    await pause_player(client, chat_id, callback_query.from_user.mention)

@Client.on_callback_query(filters.regex(r"^resume_(\d+)$"))
async def resume_callback(client, callback_query):
    chat_id = int(callback_query.matches[0].group(1))
    await callback_query.answer()
    if not config.is_playing_now.get(chat_id):
        return await callback_query.edit_message_text("⚠️ لا يوجد تشغيل حالياً.")
    await resume_player(client, chat_id, callback_query.from_user.mention)

@Client.on_callback_query(filters.regex(r"^skip_(\d+)$"))
async def skip_callback(client, callback_query):
    chat_id = int(callback_query.matches[0].group(1))
    await callback_query.answer()
    if not config.is_playing_now.get(chat_id):
        return await callback_query.edit_message_text("⚠️ لا يوجد تشغيل حالياً.")
    await skip_player(client, chat_id, callback_query.from_user.mention)

@Client.on_callback_query(filters.regex(r"^stop_(\d+)$"))
async def stop_callback(client, callback_query):
    chat_id = int(callback_query.matches[0].group(1))
    await callback_query.answer()
    if not config.is_playing_now.get(chat_id):
        return await callback_query.edit_message_text("⚠️ لا يوجد تشغيل حالياً.")
    await stop_player(client, chat_id, callback_query.from_user.mention)

async def pause_player(client, chat_id, requester):
    if not config.is_playing_now.get(chat_id):
        return
    try:
        await config.call_py.pause(chat_id)
        config.playback_offset[chat_id] += time.time() - config.playback_start_time.get(chat_id, time.time())
       
        current = config.current_playing.get(chat_id, {})
        title = current.get("title", "غير معروف")
        dur_str = current.get("duration_str", "00:00")
        text = f" **متوقف مؤقتاً**\n\n**العنوان:** {title}\n**المدة:** {dur_str}\n**بواسطة:** {requester}"
        await edit_player_message(client, chat_id, text)
    except Exception as e:
        print(f"Pause error: {e}")

async def resume_player(client, chat_id, requester):
    if not config.is_playing_now.get(chat_id):
        return
    try:
        await config.call_py.resume(chat_id)
        config.playback_start_time[chat_id] = time.time()
        current = config.current_playing.get(chat_id, {})
        title = current.get("title", "غير معروف")
        dur_str = current.get("duration_str", "00:00")
        text = f"️ **تشغيل**\n\n**العنوان:** {title}\n**المدة:** {dur_str}\n**بواسطة:** {requester}"
        await edit_player_message(client, chat_id, text)
    except Exception as e:
        print(f"Resume error: {e}")

async def skip_player(client, chat_id, requester):
    if not config.is_playing_now.get(chat_id):
        return
    current = config.current_playing.get(chat_id, {})
    title = current.get("title", "غير معروف")
    dur_str = current.get("duration_str", "00:00")

    if chat_id in config.player_messages:
        try:
            await client.delete_messages(chat_id, config.player_messages[chat_id])
        except: pass
        del config.player_messages[chat_id]
 
    await play_next(chat_id, force_skip=True)
    # سيتم إرسال رسالة جديدة تلقائياً عبر play_next (تعديل في utils.py)

async def stop_player(client, chat_id, requester):
    if not config.is_playing_now.get(chat_id):
        return
  
    config.music_queue[chat_id] = []
    config.repeat_mode[chat_id] = False
    config.current_playing[chat_id] = None
    config.is_playing_now[chat_id] = False
    try:
        await config.call_py.leave_call(chat_id)
    except: pass
   
    if chat_id in config.player_messages:
        try:
            await client.delete_messages(chat_id, config.player_messages[chat_id])
        except: pass
        del config.player_messages[chat_id]