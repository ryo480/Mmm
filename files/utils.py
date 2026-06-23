import os
import time
import asyncio
import yt_dlp
from pytgcalls.types import MediaStream
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from files import config

async def quick_react(*args, **kwargs):
    pass

async def check_disabled(client, message):
    if message.chat and message.chat.id in config.bot_cache.get("disabled_groups", []):
        try:
            dev = await client.get_users(config.OWNER_ID)
            dev_name = f"[{dev.first_name}](tg://user?id={config.OWNER_ID})"
        except:
            dev_name = f"[المطور](tg://user?id={config.OWNER_ID})"
        await message.reply(f"تم تعطيل البوت بواسطة المطور.\nراسل {dev_name} للتفعيل.", disable_web_page_preview=True)
        return True
    return False

def get_youtube_info(query):
    ydl_opts = {'quiet': True, 'noplaylist': True, 'nocheckcertificate': True, 'geo_bypass': True}
    if config.COOKIE_DATA: ydl_opts['cookiefile'] = "cookies.txt"
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch1:{query}", download=False)
            if 'entries' in info and info['entries']:
                entry = info['entries'][0]
                return {"id": entry.get("id"), "title": entry.get("title"), "duration": entry.get("duration", 0), "url": entry.get("webpage_url")}
    except: pass
    return None

def download_youtube_file(url, is_video=False):
    if not os.path.exists("downloads"): os.makedirs("downloads")
    ydl_opts = {'format': 'best[ext=mp4]' if is_video else 'bestaudio[ext=m4a]/bestaudio/best', 'outtmpl': 'downloads/%(id)s.%(ext)s', 'quiet': True}
    if config.COOKIE_DATA:
        with open("cookies.txt", "w") as f: f.write(config.COOKIE_DATA)
        ydl_opts['cookiefile'] = "cookies.txt"
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        return ydl.prepare_filename(info)

async def background_upload_by_id(client, file_path, yt_id, title, is_video):
    if not config.STORAGE_CHANNEL_ID or not file_path or not os.path.exists(file_path): return
    caption = f"فيديو مخزن\n{title}\nID: {yt_id}" if is_video else f"صوت مخزن\n{title}\nID: {yt_id}"
    cache_type = "video" if is_video else "audio"
    try:
        if is_video: msg = await client.send_video(config.STORAGE_CHANNEL_ID, video=file_path, caption=caption)
        else: msg = await client.send_audio(config.STORAGE_CHANNEL_ID, audio=file_path, caption=caption)
        config.bot_cache[cache_type][yt_id] = msg.id
        config.bot_cache[cache_type][title.lower()] = msg.id
        config.save_cache()
    except: pass

def get_player_buttons(chat_id):
    buttons = [
        [
            InlineKeyboardButton(" إيقاف مؤقت", callback_data=f"pause_{chat_id}"),
            InlineKeyboardButton("️ اكتمال", callback_data=f"resume_{chat_id}"),
            InlineKeyboardButton(" تخطي", callback_data=f"skip_{chat_id}")
        ],
        [InlineKeyboardButton(" إغلاق", callback_data=f"stop_{chat_id}")]
    ]
    return InlineKeyboardMarkup(buttons)

async def edit_player_message(client, chat_id, text):
    if chat_id not in config.player_messages:
        return
    try:
        await client.edit_message_text(
            chat_id,
            config.player_messages[chat_id],
            text,
            reply_markup=get_player_buttons(chat_id)
        )
    except Exception as e:
        print(f"Edit error: {e}")

async def send_player_message(client, chat_id, title, dur_str, requester):
    
    from files.play import send_or_edit_player_message
    await send_or_edit_player_message(client, chat_id, title, dur_str, requester)

async def play_next(chat_id, force_skip=False):
  
    if chat_id in config.current_playing and config.current_playing[chat_id]:
        old_path = config.current_playing[chat_id].get("path", "")
        if "seek_" in old_path and os.path.exists(old_path):
            try: os.remove(old_path)
            except: pass

    if not force_skip and config.repeat_mode.get(chat_id) and config.current_playing.get(chat_id):
        next_track = config.current_playing[chat_id]
    elif chat_id in config.music_queue and config.music_queue[chat_id]:
        next_track = config.music_queue[chat_id].pop(0)
    else:
 
        config.current_playing[chat_id] = None
        config.is_playing_now[chat_id] = False
     
        if chat_id in config.player_messages:
            try:
                await config.bot.delete_messages(chat_id, config.player_messages[chat_id])
            except: pass
            del config.player_messages[chat_id]
        try:
            await asyncio.sleep(1.2)
            await config.call_py.leave_call(chat_id)
        except: pass
        return

    config.current_playing[chat_id] = next_track
    config.is_playing_now[chat_id] = True
    config.playback_start_time[chat_id] = time.time()
    config.playback_offset[chat_id] = 0
    
    try:
        stream_obj = MediaStream(next_track["path"])
        try: await config.call_py.change_stream(chat_id, stream_obj)
        except: await config.call_py.play(chat_id, stream_obj)
        
        if chat_id in config.player_messages:
            try:
                await config.bot.delete_messages(chat_id, config.player_messages[chat_id])
            except: pass
            del config.player_messages[chat_id]
        
        from files.play import send_or_edit_player_message
        title = next_track.get("title", "غير معروف")
        dur_str = next_track.get("duration_str", "00:00")
        requester = next_track.get("requester", "غير معروف")
        await send_or_edit_player_message(config.bot, chat_id, title, dur_str, requester)
        
    except Exception as e:
        print(f"Play next error: {e}")
      
        await play_next(chat_id, force_skip=True)

def setup_pytgcalls_handlers():
    @config.call_py.on_update()
    async def update_handler(client, update):
        update_name = type(update).__name__
        if update_name in ["StreamAudioEnded", "StreamVideoEnded", "StreamEnd"]:
            chat_id = getattr(update, "chat_id", None)
            if chat_id and not config.is_seeking.get(chat_id) and config.is_playing_now.get(chat_id):
                await play_next(chat_id)