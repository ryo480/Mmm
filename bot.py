import os
import asyncio
from pyrogram import Client
from files import config  # استدعاء الإعدادات من مجلد files

# تحميل قاعدة البيانات
config.load_cache()

# المايسترو: البوت سيقرأ مجلد files ويشغل كل الأوامر التي بداخله
app = Client(
    "MusicBot",
    api_id=config.API_ID,
    api_hash=config.API_HASH,
    bot_token=config.BOT_TOKEN,
    plugins=dict(root="files")  # توجيه البوت لمجلد files
)
config.bot = app

async def main():
    await app.start()
    print("🚀 Bot is Working Modularly from 'files' folder!")
    if config.STORAGE_CHANNEL_LINK:
        try:
            clean_link = config.STORAGE_CHANNEL_LINK.replace("https://t.me/", "").replace("@", "")
            config.STORAGE_CHANNEL_ID = (await app.get_chat(clean_link)).id
        except: pass
    await asyncio.Event().wait()

if __name__ == "__main__":
    if not os.path.exists("downloads"): os.makedirs("downloads")
    asyncio.get_event_loop().run_until_complete(main())
