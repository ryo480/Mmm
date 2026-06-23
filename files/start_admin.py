from pyrogram import Client, filters
from pyrogram.types import ReplyKeyboardMarkup, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton
from telethon import TelegramClient
from telethon.sessions import StringSession
from pytgcalls import PyTgCalls
from files import config
from files.utils import setup_pytgcalls_handlers

@Client.on_message(filters.command(["start", "بدء"], prefixes=["/", ""]) & filters.private)
async def start_cmd(client, message):
    if message.from_user.id == config.OWNER_ID:
        buttons = ReplyKeyboardMarkup([
            ["إضافة مساعد", "حذف مساعد"],
            ["إضافة صورة", "حذف صورة"]
        ], resize_keyboard=True)
        await message.reply(" لوحة تحكم المطور الذكية:", reply_markup=buttons)
    else:
        caption = " أهلاً بك! أنا بوت تشغيل الصوتيات والفيديو في المجموعات.\n\nيمكنك إضافتي إلى مجموعتك أو قناتك للاستفادة من خدماتي."
        inline_buttons = [
            [InlineKeyboardButton(" المطور", callback_data="dev_info")],
            [InlineKeyboardButton(" قناة البوت", url=config.BOT_CHANNEL_LINK)],
            [InlineKeyboardButton(" اضفني", callback_data="add_me")]
        ]
        reply_markup = InlineKeyboardMarkup(inline_buttons)
        bot_image = config.bot_cache.get("bot_image")
        if bot_image:
            await message.reply_photo(photo=bot_image, caption=caption, reply_markup=reply_markup)
        else:
            await message.reply(caption, reply_markup=reply_markup)

@Client.on_callback_query(filters.regex("^add_me$"))
async def add_me_callback(client, callback_query):
    bot_username = (await client.get_me()).username
    buttons = [
        [InlineKeyboardButton(" إضافة إلى قناة", url=f"https://t.me/{bot_username}?startchannel=true&admin=delete_messages+restrict_members")],
        [InlineKeyboardButton(" إضافة إلى مجموعة", url=f"https://t.me/{bot_username}?startgroup=true&admin=delete_messages+restrict_members")]
    ]
    # تعديل الرسالة الحالية بدلاً من إرسال رسالة جديدة
    await callback_query.edit_message_text(
        "اختر طريقة الإضافة:",
        reply_markup=InlineKeyboardMarkup(buttons)
    )
    await callback_query.answer()

@Client.on_callback_query(filters.regex("^dev_info$"))
async def dev_info_callback(client, callback_query):
    try:
        user = await client.get_users(config.OWNER_ID)
        name = user.mention
        username = f"@{user.username}" if user.username else "لا يوجد"
        bio = (await client.get_chat(config.OWNER_ID)).bio or "لا يوجد بايو"
        user_id = user.id
        text = (
            f" **معلومات المطور:**\n\n"
            f" **الاسم:** {name}\n"
            f" **ID:** `{user_id}`\n"
            f" **اليوزر:** {username}\n"
            f" **البايو:** {bio}"
        )
        # حذف رسالة الكول باك وإرسال معلومات المطور
        await callback_query.message.delete()
        photos = [p async for p in client.get_chat_photos(config.OWNER_ID)]
        if photos:
            await callback_query.message.reply_photo(photo=photos[0].file_id, caption=text)
        else:
            await callback_query.message.reply(text)
    except Exception as e:
        await callback_query.message.reply(f" تعذر جلب معلومات المطور.")
    await callback_query.answer()

# ===== باقي الكود الخاص بإدارة المساعد والصورة (بدون تعديل) =====

@Client.on_message(filters.private & (filters.text | filters.photo))
async def handle_admin(client, message):
    if message.from_user.id != config.OWNER_ID: return
    
    state = config.user_states.get(config.OWNER_ID)
    if state == "wait_image":
        if message.photo:
            config.bot_cache["bot_image"] = message.photo.file_id
            config.save_cache()
            config.user_states[config.OWNER_ID] = None
            buttons = ReplyKeyboardMarkup([["إضافة مساعد", "حذف مساعد"], ["إضافة صورة", "حذف صورة"]], resize_keyboard=True)
            await message.reply(" تم حفظ الصورة بنجاح وستظهر في كليشة البدء.", reply_markup=buttons)
        else:
            await message.reply(" يرجى إرسال صورة صالحة.")
        return

    if not message.text: return
    text = message.text.strip()
    
    if text == "إضافة صورة":
        config.user_states[config.OWNER_ID] = "wait_image"
        await message.reply("أرسل الصورة الآن ليتم حفظها كصورة للبوت:", reply_markup=ReplyKeyboardRemove())
    elif text == "حذف صورة":
        config.bot_cache["bot_image"] = None
        config.save_cache()
        await message.reply(" تم حذف الصورة بنجاح. البوت سيعرض النص فقط.")
    elif text == "إضافة مساعد":
        config.user_states[config.OWNER_ID] = "wait_session"
        await message.reply("أرسل جلسة تيلثون الحساب المساعد:", reply_markup=ReplyKeyboardRemove())
    elif text == "حذف مساعد":
        if config.assistant_client:
            try: await config.call_py.leave_call(message.chat.id); await config.assistant_client.disconnect()
            except: pass
            config.assistant_client, config.call_py, config.assistant_id = None, None, None
            await message.reply("تم فصل المساعد.")
    elif state == "wait_session":
        config.user_states[config.OWNER_ID] = None
        try:
            config.assistant_client = TelegramClient(StringSession(text), config.API_ID, config.API_HASH)
            await config.assistant_client.connect()
            config.assistant_id = (await config.assistant_client.get_me()).id
            config.call_py = PyTgCalls(config.assistant_client)
            setup_pytgcalls_handlers()
            await config.call_py.start()
            buttons = ReplyKeyboardMarkup([["إضافة مساعد", "حذف مساعد"], ["إضافة صورة", "حذف صورة"]], resize_keyboard=True)
            await message.reply(" تم التشغيل والاتصال!", reply_markup=buttons)
        except Exception as e: await message.reply(f" خطأ: {e}")