import random
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from files import config

# قائمة الأسئلة العشوائية لأمر (كت) - 50 سؤال منوع
CUT_QUESTIONS = [
    "أكثر شيء تندم عليه؟", "مكان تتمنى السفر إليه؟", "أكلة مستحيل تاكلها؟", "شخصيتك في 3 كلمات؟", 
    "أكثر تطبيق تستخدمه؟", "لو معاك مليون دولار هتعمل ايه؟", "أغنيتك المفضلة حالياً؟", "أفضل صديق لك على التليجرام؟",
    "شيء يجعلك تبتسم دائماً؟", "أكبر مخاوفك؟", "صفة تكرهها في نفسك؟", "لو رجع بك الزمن، ماذا ستغير؟",
    "أكثر موقف مضحك حدث لك؟", "موهبة تتمنى امتلاكها؟", "فيلمك المفضل؟", "أخر كذبة كذبتها؟",
    "كلمة ترددها دائماً؟", "هل تؤمن بالحب من أول نظرة؟", "ما هو حلمك الأكبر؟", "هل تفضل الليل أم النهار؟",
    "لونك المفضل؟", "هل أنت شخص متسامح؟", "أكثر شيء يعصبك؟", "هل تفضل الصيف أم الشتاء؟",
    "لو أصبحت غير مرئي ليوم واحد، ماذا ستفعل؟", "هل تحب القراءة؟", "أفضل نصيحة تلقيتها في حياتك؟", "ما هو رقمك المفضل؟",
    "شيء غريب تحب أكله؟", "هل تخاف من الأماكن المرتفعة؟", "أكثر شيء تحبه في شخصيتك؟", "ما هو برجك؟",
    "هل أنت شخص اجتماعي أم انطوائي؟", "أكثر مادة كنت تكرهها في المدرسة؟", "ما هو مشروبك المفضل؟", "هل تجيد الطبخ؟",
    "اسم ولد وبنت مفضلين لديك؟", "هل بكيت مؤخراً؟ ولماذا؟", "هل تفضل العيش في الريف أم المدينة؟", "حيوانك المفضل؟",
    "من هو الشخص الذي تثق به أكثر من غيره؟", "هل تفضل الشهرة أم المال؟", "أكثر شيء يضيع وقتك؟", "هل تستطيع العيش بدون إنترنت؟",
    "لو كان بإمكانك قراءة أفكار شخص واحد، من تختار؟", "هل أنت شخص غيور؟", "ما هو أسوأ يوم في حياتك؟", "هل تحب المفاجآت؟",
    "شيء مجنون تتمنى تجربته؟", "رسالة توجهها لشخص في بالك؟"
]

@Client.on_message(filters.command(["مين مشغل"], prefixes=["", "/", "!"]) & filters.group)
async def who_playing_cmd(client, message):
    chat_id = message.chat.id
    if not config.is_playing_now.get(chat_id):
        return await message.reply("لا يوجد شيء قيد التشغيل حالياً")
    
    current = config.current_playing.get(chat_id, {})
    requester = current.get("requester", "غير معروف")
    title = current.get("title", "غير معروف")
    await message.reply(f"المقطع الحالي: {title}\nتم التشغيل بواسطة: {requester}")

@Client.on_message(filters.command(["ايدي", "ا"], prefixes=["", "/", "!"]) & filters.group)
async def id_command(client, message):
    user_id = message.from_user.id
    mention = message.from_user.mention
    
    try:
        chat_info = await client.get_chat(user_id)
        bio = chat_info.bio if chat_info.bio else "لا يوجد"
    except: bio = "لا يوجد"

    text = f"الاسم: {mention}\nايدي: `{user_id}`\nالبايو: {bio}"
    
    if user_id not in config.likes_db: config.likes_db[user_id] = {}
    likes_count = len(config.likes_db[user_id])
    markup = InlineKeyboardMarkup([[InlineKeyboardButton(f"❤️ {likes_count}", callback_data=f"like_{user_id}")]])

    try:
        photos = [p async for p in client.get_chat_photos(user_id, limit=1)]
        if photos: await message.reply_photo(photos[0].file_id, caption=text, reply_markup=markup)
        else: await message.reply(text, reply_markup=markup)
    except:
        await message.reply(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^like_(\d+)"))
async def like_callback(client, callback_query):
    target_id = int(callback_query.matches[0].group(1))
    clicker_id = callback_query.from_user.id
    clicker_mention = callback_query.from_user.mention

    if target_id not in config.likes_db: config.likes_db[target_id] = {}
    
    if clicker_id in config.likes_db[target_id]:
        return await callback_query.answer("لقد قمت بضغط القلب مسبقاً", show_alert=False)

    config.likes_db[target_id][clicker_id] = clicker_mention
    likes_count = len(config.likes_db[target_id])
    
    markup = InlineKeyboardMarkup([[InlineKeyboardButton(f"❤️ {likes_count}", callback_data=f"like_{target_id}")]])
    await callback_query.edit_message_reply_markup(reply_markup=markup)
    await callback_query.answer("تم إضافة قلب", show_alert=False)

@Client.on_message(filters.command(["المعجبين"], prefixes=["", "/", "!"]) & filters.group)
async def admirers_command(client, message):
    user_id = message.from_user.id
    if user_id not in config.likes_db or not config.likes_db[user_id]:
        return await message.reply("لا يوجد لديك معجبين حتى الآن")
    
    text = "قائمة المعجبين:\n\n"
    for idx, (uid, mention) in enumerate(config.likes_db[user_id].items(), 1):
        text += f"{idx}- {mention}\n"
    
    await message.reply(text)

@Client.on_message(filters.command(["كت"], prefixes=["", "/", "!"]) & filters.group)
async def cut_command(client, message):
    question = random.choice(CUT_QUESTIONS)
    await message.reply(f"سؤال كت:\n\n{question}")
