import os
import json

API_ID = int(os.environ.get("API_ID", 0))
API_HASH = os.environ.get("API_HASH", "")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
OWNER_ID = int(os.environ.get("OWNER_ID", 0))
STORAGE_CHANNEL_LINK = os.environ.get("STORAGE_CHANNEL", "").strip()
COOKIE_DATA = os.environ.get("COOKIE_DATA", "").strip()
BOT_CHANNEL_LINK = os.environ.get("BOT_CHANNEL", "").strip()

bot = None
assistant_client = None
call_py = None
assistant_id = None
STORAGE_CHANNEL_ID = None

CACHE_FILE = "bot_cache.json"
bot_cache = {"audio": {}, "video": {}, "disabled_groups": [], "bot_image": None}
music_queue = {}
current_playing = {}
is_playing_now = {}
playback_start_time = {}
playback_offset = {}
is_seeking = {}
repeat_mode = {}
user_states = {}
likes_db = {}
player_messages = {}  # chat_id -> message_id لرسالة التشغيل

def load_cache():
    global bot_cache
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                bot_cache.update(data)
        except: pass

def save_cache():
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(bot_cache, f, ensure_ascii=False, indent=4)