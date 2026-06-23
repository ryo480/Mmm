import time
import asyncio
from pyrogram import Client, filters
from pyrogram.errors import UserNotParticipant
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from telethon.tl.functions.messages import ImportChatInviteRequest
from pytgcalls.types import MediaStream
from files import config
from files.utils import get_youtube_info, download_youtube_file, background_upload_by_id, check_disabled

def get_player_buttons(chat_id):

    buttons = [
        [
            InlineKeyboardButton("إيقاف مؤقت", callback_data=f"pause_{chat_id}"),
            InlineKeyboardButton("️ اكتمال", callback_data=f"resume_{chat_id}"),
            InlineKeyboardButton(" تخطي", callback_data=f"skip_{chat_id}")
        ],
        [InlineKeyboardButton(" إغلاق", callback_data=f"stop_{chat_id}")]
    ]
    return InlineKeyboardMarkup(buttons)

async def send_or_edit_player_message(client, chat_id, title, dur_str, requester):
    """إرسال رسالة التشغيل مع الأزرار، وتخزين معرفها"""
    caption = (
        f" **تم التشغيل**\n\n"
        f"**العنوان:** {title}\n"
        f"**المدة:** {dur_str}\n"
        f"**بواسطة:** {requester}"
    )
    bot_image = config.bot_cache.get("bot_image")
    markup = get_player_buttons(chat_id)
    
    if chat_id in config.player_messages:
        try:
            await client.delete_messages(chat_id, config.player_messages[chat_id])
        except:
            pass
    
    if bot_image:
        msg = await client.send_photo(chat_id, photo=bot_image, caption=caption, reply_markup=markup)
    else:
        msg = await client.send_message(chat_id, caption, reply_markup=markup)
    
    config.player_messages[chat_id] = msg.id
    return msg

@Client.on_message(filters.command(["تشغيل", "شغل", "فيديو", "فيد"], prefixes=["", "/", "!"]) & filters.group)
async def play_command(client, message):
    if await check_disabled(client, message): return
    if not config.call_py or not config.assistant_id: return
    
    status_msg = await message.reply("جاري التشغيل")
    
    chat_id = message.chat.id
    is_video = message.command[0] in ["فيديو", "فيد"]
    cache_dict = config.bot_cache["video"] if is_video else config.bot_cache["audio"]
    media_path, title, duration = None, "", 0

    if message.reply_to_message and getattr(message.reply_to_message, 'media', None):
        obj = message.reply_to_message.audio or message.reply_to_message.voice or message.reply_to_message.video
        title = getattr(obj, "title", "مقطع محلي")
        duration = getattr(obj, "duration", 0)
        media_path = await message.reply_to_message.download(file_name=f"downloads/reply_{chat_id}.{'mp4' if is_video else 'm4a'}")
    else:
        if len(message.command) < 2:
            return await status_msg.edit("يرجى كتابة اسم الأغنية بعد الأمر")
        
        query = message.text.split(" ", 1)[1].strip()
        search_q = query.lower()
        cached_msg_id = next((msg_id for key, msg_id in cache_dict.items() if search_q in key), None)
        
        if cached_msg_id and config.STORAGE_CHANNEL_ID:
            try:
                cached_msg = await client.get_messages(config.STORAGE_CHANNEL_ID, cached_msg_id)
                media_path = await cached_msg.download(file_name=f"downloads/cached_{chat_id}.{'mp4' if is_video else 'm4a'}")
                title = query
            except: media_path = None

        if not media_path:
            yt_info = await asyncio.to_thread(get_youtube_info, query)
            if not yt_info: 
                return await status_msg.edit("لم يتم العثور على نتائج")
            
            yt_id, title, duration = yt_info["id"], yt_info["title"], yt_info["duration"]
            media_path = await asyncio.to_thread(download_youtube_file, yt_info["url"], is_video)
            asyncio.create_task(background_upload_by_id(client, media_path, yt_id, title, is_video))

    try: await client.get_chat_member(chat_id, config.assistant_id)
    except UserNotParticipant:
        try:
            link = await client.export_chat_invite_link(chat_id)
            await config.assistant_client(ImportChatInviteRequest(link.split("/")[-1].replace("+", "")))
        except: 
            return await status_msg.edit("تعذر انضمام المساعد للمكالمة")

    user_mention = message.from_user.mention
    mins, secs = divmod(duration, 60)
    dur_str = f"{mins:02d}:{secs:02d}"

    track_info = {
        "path": media_path, 
        "original_path": media_path, 
        "title": title, 
        "type": "video" if is_video else "audio", 
        "duration": duration,
        "duration_str": dur_str,
        "requester": user_mention
    }

    if config.is_playing_now.get(chat_id):
        config.music_queue.setdefault(chat_id, []).append(track_info)
        await status_msg.delete()
        await message.reply(
            f" تمت الإضافة للطابور\n\n"
            f"**العنوان:** {title}\n"
            f"**المدة:** {dur_str}\n"
            f"**بواسطة:** {user_mention}"
        )
    else:
        config.current_playing[chat_id] = track_info
        config.is_playing_now[chat_id] = True
        config.playback_start_time[chat_id] = time.time()
        config.playback_offset[chat_id] = 0
        try:
            await config.call_py.play(chat_id, MediaStream(media_path))
            await status_msg.delete()
            await send_or_edit_player_message(client, chat_id, title, dur_str, user_mention)
        except Exception as e:
            config.is_playing_now[chat_id] = False
            await status_msg.edit(f" حدث خطأ أثناء التشغيل: {e}")