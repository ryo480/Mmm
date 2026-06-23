import os
import json
import random
import asyncio
from datetime import datetime
from pyrogram import Client, filters
from pyrogram.types import Message
from files import config

DATA_FILE = "bank_data.json"

def load_data():
    if not os.path.exists(DATA_FILE):
        return {
            "users": {},
            "daily_claimed": {},
            "tip_claimed": {},
            "protection": {},
            "wanted_level": {},
            "loans": {},
            "shop": {
                "قفاز حرامي": {"price": 5000, "effect": "steal", "value": 20},
                "قبعة الحظ": {"price": 3000, "effect": "luck", "value": 15},
                "بطاقة هوية مزورة": {"price": 10000, "effect": "bribe", "value": 1},
                "خريطة الكنز": {"price": 7000, "effect": "treasure", "value": 2}
            }
        }
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def get_user(user_id):
    data = load_data()
    uid = str(user_id)
    if uid not in data["users"]:
        data["users"][uid] = {"balance": 1000, "inventory": [], "wanted": 0, "projects": []}
        save_data(data)
    return data["users"][uid]

def update_balance(user_id, amount):
    data = load_data()
    user = get_user(user_id)
    user["balance"] += amount
    data["users"][str(user_id)] = user
    save_data(data)
    return user["balance"]

# --- التعديل هنا: إضافة group=1 لمنع تعارض هذا الملف مع باقي الأوامر ---
@Client.on_message(filters.text & filters.group, group=1)
async def bank_commands(client: Client, message: Message):
    text = message.text.strip()
    user_id = message.from_user.id
    reply = message.reply_to_message

    if text == "انشاء حساب بنكي":
        data = load_data()
        if str(user_id) in data["users"]:
            await message.reply_text("⚠️ لديك حساب بالفعل!")
        else:
            data["users"][str(user_id)] = {"balance": 1000, "inventory": [], "wanted": 0, "projects": []}
            save_data(data)
            await message.reply_text("تم إنشاء حسابك البنكي بنجاح! رصيدك 1000$")

    elif text == "حذف حساب بنكي":
        data = load_data()
        if str(user_id) in data["users"]:
            del data["users"][str(user_id)]
            save_data(data)
            await message.reply_text("تم حذف حسابك نهائياً.")
        else:
            await message.reply_text("⚠️ ليس لديك حساب لحذفه.")

    elif text == "بنكي":
        user = get_user(user_id)
        await message.reply_text(f"💰 رصيدك الحالي: {user['balance']}$")

    elif text == "بنكه" and reply:
        target = reply.from_user.id
        user = get_user(target)
        await message.reply_text(f"💰 رصيد {reply.from_user.first_name}: {user['balance']}$")

    elif text == "راتب":
        data = load_data()
        last = data["daily_claimed"].get(str(user_id), 0)
        if datetime.now().timestamp() - last > 86400:
            update_balance(user_id, 1000)
            data["daily_claimed"][str(user_id)] = datetime.now().timestamp()
            save_data(data)
            await message.reply_text("تم أخذ الراتب اليومي (+1000$)")
        else:
            await message.reply_text("يمكنك أخذ الراتب مرة كل 24 ساعة.")

    elif text in ["بقشيش", "بخشيش"]:
        data = load_data()
        last = data["tip_claimed"].get(str(user_id), 0)
        if datetime.now().timestamp() - last > 3600:
            amount = random.randint(100, 500)
            update_balance(user_id, amount)
            data["tip_claimed"][str(user_id)] = datetime.now().timestamp()
            save_data(data)
            await message.reply_text(f"شخص كريم أعطاك بقشيش {amount}$")
        else:
            await message.reply_text("يمكنك أخذ بقشيش كل ساعة.")

    elif text.startswith("استثمار "):
        try:
            amount = int(text.split()[1])
            user = get_user(user_id)
            if user["balance"] >= amount:
                win = random.choice([True, False])
                if win:
                    new_amount = amount * 2
                    update_balance(user_id, new_amount - amount)
                    await message.reply_text(f"استثمار ناجح! ربحت {new_amount}$")
                else:
                    update_balance(user_id, -amount)
                    await message.reply_text(f"استثمار فاشل! خسرت {amount}$")
            else:
                await message.reply_text("رصيدك غير كافٍ.")
        except:
            await message.reply_text("استخدم: استثمار + المبلغ")

    elif text.startswith("مراهنة "):
        try:
            amount = int(text.split()[1])
            user = get_user(user_id)
            if user["balance"] >= amount:
                win = random.random() < 0.3
                if win:
                    new_amount = amount * 2
                    update_balance(user_id, new_amount - amount)
                    await message.reply_text(f"فزت بالمراهنة! ربحت {new_amount}$")
                else:
                    update_balance(user_id, -amount)
                    await message.reply_text(f"خسرت المراهنة! خسرت {amount}$")
            else:
                await message.reply_text("رصيدك غير كافٍ.")
        except:
            await message.reply_text("استخدم: مراهنة + المبلغ")

    elif text == "كنز":
        prizes = [0, 100, 200, 500, 1000, 5000, -200, -500]
        prize = random.choice(prizes)
        update_balance(user_id, prize)
        if prize > 0:
            await message.reply_text(f"فتحت كنزاً ووجدت {prize}$!")
        else:
            await message.reply_text(f"الكنز كان فخاً! خسرت {abs(prize)}$")

    elif text in ["زرف", "سرقه"] and reply:
        thief = user_id
        target = reply.from_user.id
        if thief == target:
            await message.reply_text("لا يمكنك سرقة نفسك!")
            return
        data = load_data()
        if str(target) in data["protection"] and data["protection"][str(target)] > datetime.now().timestamp():
            await message.reply_text("هذا المستخدم لديه حماية ولا يمكن سرقته!")
            return
        target_data = get_user(target)
        if target_data["balance"] <= 0:
            await message.reply_text("هذا الشخص مفلس!")
            return
        thief_data = get_user(thief)
        steal_bonus = 20 if "قفاز حرامي" in thief_data["inventory"] else 0
        success_chance = 70 + steal_bonus
        success = random.randint(1, 100) <= success_chance
        if success:
            amount = random.randint(1, int(target_data["balance"] * 0.3))
            update_balance(thief, amount)
            update_balance(target, -amount)
            data["wanted_level"][str(thief)] = data["wanted_level"].get(str(thief), 0) + 1
            save_data(data)
            await message.reply_text(f"سرقت {amount}$ من {reply.from_user.first_name}")
        else:
            penalty = random.randint(50, 200)
            update_balance(thief, -penalty)
            await message.reply_text(f"فشلت في السرقة وتم غرامتك {penalty}$")

    elif text.startswith("تحويل ") and reply:
        try:
            amount = int(text.split()[1])
            sender = user_id
            receiver = reply.from_user.id
            sender_data = get_user(sender)
            if sender_data["balance"] >= amount:
                update_balance(sender, -amount)
                update_balance(receiver, amount)
                await message.reply_text(f"تم تحويل {amount}$ إلى {reply.from_user.first_name}")
            else:
                await message.reply_text("رصيدك غير كافي.")
        except:
            await message.reply_text("استخدم: تحويل + المبلغ (بالرد)")

    elif text == "حمايه اموالي":
        cost = 5000
        user = get_user(user_id)
        if user["balance"] >= cost:
            update_balance(user_id, -cost)
            data = load_data()
            data["protection"][str(user_id)] = datetime.now().timestamp() + 21600
            save_data(data)
            await message.reply_text("تم تفعيل الحماية لمدة 6 ساعات")
        else:
            await message.reply_text(f"تحتاج إلى {cost}$ لشراء الحماية.")

    elif text == "توب الفلوس":
        data = load_data()
        sorted_users = sorted(data["users"].items(), key=lambda x: x[1]["balance"], reverse=True)[:10]
        msg = "ترتيب الأغنياء\n"
        for i, (uid, info) in enumerate(sorted_users, 1):
            try:
                user = await client.get_users(int(uid))
                name = user.first_name
            except:
                name = f"مستخدم {uid}"
            msg += f"{i}. {name}: {info['balance']}$\n"
        await message.reply_text(msg)

    elif text == "توب الحراميه":
        data = load_data()
        wanted_list = data.get("wanted_level", {})
        sorted_wanted = sorted(wanted_list.items(), key=lambda x: x[1], reverse=True)[:10]
        msg = "أكثر الحراميه مطلوبين\n"
        for i, (uid, level) in enumerate(sorted_wanted, 1):
            try:
                user = await client.get_users(int(uid))
                name = user.first_name
            except:
                name = f"مستخدم {uid}"
            msg += f"{i}. {name}: مستوى المطلوب {level}\n"
        await message.reply_text(msg)

    elif text.startswith("اضف فلوس ") and reply and user_id == config.OWNER_ID:
        try:
            amount = int(text.split()[2])
            target = reply.from_user.id
            update_balance(target, amount)
            await message.reply_text(f"تم إضافة {amount}$ إلى المستخدم.")
        except:
            await message.reply_text("استخدم: اضف فلوس + المبلغ (بالرد)")

    elif text == "تصفير البنك" and user_id == config.OWNER_ID:
        if os.path.exists(DATA_FILE):
            os.remove(DATA_FILE)
        await message.reply_text("تم تصفير البنك وحذف جميع البيانات.")

    elif text == "عجله الحظ":
        results = [-500, -200, 0, 100, 200, 500, 1000, 5000]
        win = random.choice(results)
        update_balance(user_id, win)
        await message.reply_text(f"أتت العجلة على... {win}$")

    elif text == "شرطه" and reply:
        target = reply.from_user.id
        data = load_data()
        wanted = data.get("wanted_level", {}).get(str(target), 0)
        if wanted > 0:
            fine = wanted * 500
            update_balance(target, -fine)
            data["wanted_level"][str(target)] = 0
            save_data(data)
            await message.reply_text(f"تم القبض على {reply.from_user.first_name} وغرامته {fine}$")
        else:
            update_balance(user_id, -300)
            await message.reply_text(f"هذا الشخص ليس مطلوباً! تم خصم 300$ منك.")

    elif text == "رشوه":
        data = load_data()
        wanted_level = data.get("wanted_level", {}).get(str(user_id), 0)
        if wanted_level > 0:
            cost = wanted_level * 1000
            user = get_user(user_id)
            if user["balance"] >= cost:
                update_balance(user_id, -cost)
                data["wanted_level"][str(user_id)] = 0
                save_data(data)
                await message.reply_text(f"تم دفع رشوة {cost}$ ومسح سوابقك.")
            else:
                await message.reply_text(f"تحتاج {cost}$ لدفع الرشوة.")
        else:
            await message.reply_text("ليس لديك أي سابقة.")

    elif text in ["دوام", "عمل"]:
        jobs = ["مبرمج", "طبيب", "مهندس", "سائق", "طباخ", "حارس"]
        job = random.choice(jobs)
        salary = random.randint(200, 800)
        update_balance(user_id, salary)
        await message.reply_text(f"عملت كـ {job} وحصلت على {salary}$")

    elif text in ["تسول", "شحاته"]:
        amount = random.randint(10, 150)
        update_balance(user_id, amount)
        await message.reply_text(f"تصدق أحدهم عليك بمبلغ {amount}$")

    elif text in ["اقتحام", "خزنه"]:
        success_chance = random.randint(1, 100)
        if success_chance <= 30:
            loot = random.randint(5000, 20000)
            update_balance(user_id, loot)
            data = load_data()
            data["wanted_level"][str(user_id)] = data["wanted_level"].get(str(user_id), 0) + 5
            save_data(data)
            await message.reply_text(f"نجحت في اقتحام البنك وسرقت {loot}$ لكنك أصبحت مطلوباً!")
        else:
            penalty = random.randint(1000, 5000)
            update_balance(user_id, -penalty)
            await message.reply_text(f"فشل الاقتحام وتم القبض عليك! غرامة {penalty}$")

    elif text in ["متجر", "السوق"]:
        data = load_data()
        shop = data["shop"]
        msg = "السوق\n"
        for item, info in shop.items():
            msg += f"{item}: {info['price']}$\n"
        msg += "\nأرسل: شراء + اسم السلعة"
        await message.reply_text(msg)

    elif text.startswith("شراء "):
        item_name = text[6:].strip()
        data = load_data()
        shop = data["shop"]
        if item_name in shop:
            price = shop[item_name]["price"]
            user = get_user(user_id)
            if user["balance"] >= price:
                update_balance(user_id, -price)
                if item_name not in user["inventory"]:
                    user["inventory"].append(item_name)
                save_data(data)
                await message.reply_text(f"تم شراء {item_name} مقابل {price}$")
            else:
                await message.reply_text("رصيدك غير كافٍ.")
        else:
            await message.reply_text("السلعة غير موجودة.\nأرسل 'متجر' لمعرفة السلع.")

    elif text.startswith("بيع "):
        item_name = text[4:].strip()
        user = get_user(user_id)
        if item_name in user["inventory"]:
            data = load_data()
            price = data["shop"][item_name]["price"] // 2
            user["inventory"].remove(item_name)
            update_balance(user_id, price)
            save_data(data)
            await message.reply_text(f"تم بيع {item_name} مقابل {price}$")
        else:
            await message.reply_text("ليس لديك هذه السلعة.")

    elif text in ["ممتلكاتي", "مخزني"]:
        user = get_user(user_id)
        if user["inventory"]:
            await message.reply_text(f"ممتلكاتك:\n" + "\n".join(user["inventory"]))
        else:
            await message.reply_text("ليس لديك أي ممتلكات.")

    elif text == "قروضي":
        data = load_data()
        loans = data["loans"].get(str(user_id), {"amount": 0, "due": 0})
        if loans["amount"] > 0:
            await message.reply_text(f"قرضك الحالي: {loans['amount']}$\nيجب سداده قبل {datetime.fromtimestamp(loans['due']).strftime('%Y-%m-%d')}")
        else:
            await message.reply_text("ليس لديك قروض.")

    elif text.startswith("طلب قرض "):
        try:
            amount = int(text.split()[2])
            if amount < 1000 or amount > 50000:
                await message.reply_text("القرض بين 1000$ و 50000$")
                return
            data = load_data()
            if str(user_id) in data["loans"] and data["loans"][str(user_id)]["amount"] > 0:
                await message.reply_text("لديك قرض غير مسدد.")
                return
            update_balance(user_id, amount)
            due_time = datetime.now().timestamp() + 7 * 86400
            data["loans"][str(user_id)] = {"amount": amount, "due": due_time}
            save_data(data)
            await message.reply_text(f"تم منحك قرض {amount}$. يجب سداده خلال 7 أيام.")
        except:
            await message.reply_text("استخدم: طلب قرض + المبلغ")

    elif text in ["سداد", "سداد القرض"]:
        data = load_data()
        loan = data["loans"].get(str(user_id))
        if loan and loan["amount"] > 0:
            amount = loan["amount"]
            user = get_user(user_id)
            if user["balance"] >= amount:
                update_balance(user_id, -amount)
                del data["loans"][str(user_id)]
                save_data(data)
                await message.reply_text(f"تم سداد القرض {amount}$")
            else:
                await message.reply_text(f"رصيدك غير كافٍ. تحتاج {amount}$")
        else:
            await message.reply_text("ليس لديك قرض.")

    elif text in ["مشاريع", "مصانع"]:
        projects = {
            "مزرعة دواجن": {"cost": 20000, "profit": 5000, "time": 86400},
            "مصنع بلاستيك": {"cost": 50000, "profit": 15000, "time": 172800},
            "شركة برمجيات": {"cost": 100000, "profit": 30000, "time": 259200}
        }
        msg = "المشاريع المتاحة\n"
        for name, info in projects.items():
            msg += f"{name}: التكلفة {info['cost']}$, الربح {info['profit']}$, المدة {info['time']//3600} ساعة\n"
        msg += "\nللتأسيس: تأسيس + اسم المشروع"
        await message.reply_text(msg)

    elif text.startswith("تأسيس "):
        project_name = text[8:].strip()
        projects_db = {
            "مزرعة دواجن": {"cost": 20000, "profit": 5000, "time": 86400},
            "مصنع بلاستيك": {"cost": 50000, "profit": 15000, "time": 172800},
            "شركة برمجيات": {"cost": 100000, "profit": 30000, "time": 259200}
        }
        if project_name in projects_db:
            data = load_data()
            user = get_user(user_id)
            cost = projects_db[project_name]["cost"]
            if user["balance"] >= cost:
                if any(p["name"] == project_name for p in user["projects"]):
                    await message.reply_text("لديك هذا المشروع بالفعل.")
                    return
                update_balance(user_id, -cost)
                user["projects"].append({
                    "name": project_name,
                    "profit": projects_db[project_name]["profit"],
                    "last_collect": datetime.now().timestamp(),
                    "ready_time": datetime.now().timestamp() + projects_db[project_name]["time"]
                })
                save_data(data)
                await message.reply_text(f"تم تأسيس {project_name} بنجاح!")
            else:
                await message.reply_text(f"تحتاج {cost}$ لتأسيس هذا المشروع.")
        else:
            await message.reply_text("مشروع غير معروف. أرسل 'مشاريع' للقائمة.")

    elif text.startswith("بيع "):
        project_name = text[4:].strip()
        user = get_user(user_id)
        for p in user["projects"]:
            if p["name"] == project_name:
                projects_db = {
                    "مزرعة دواجن": {"cost": 20000},
                    "مصنع بلاستيك": {"cost": 50000},
                    "شركة برمجيات": {"cost": 100000}
                }
                value = projects_db[project_name]["cost"] // 2
                user["projects"].remove(p)
                update_balance(user_id, value)
                save_data(load_data())
                await message.reply_text(f"تم بيع {project_name} مقابل {value}$")
                return
        await message.reply_text("ليس لديك هذا المشروع.")

    elif text == "مشاريعي":
        user = get_user(user_id)
        if user["projects"]:
            msg = "مشاريعك\n"
            now = datetime.now().timestamp()
            for p in user["projects"]:
                ready = "جاهز للجمع" if now >= p["ready_time"] else "لم يحن وقت الجمع"
                msg += f"{p['name']}: ربح {p['profit']}$ - {ready}\n"
            await message.reply_text(msg)
        else:
            await message.reply_text("ليس لديك أي مشاريع.")

    elif text == "جمع ارباح":
        user = get_user(user_id)
        if not user["projects"]:
            await message.reply_text("ليس لديك مشاريع لجمع أرباحها.")
            return
        now = datetime.now().timestamp()
        total_profit = 0
        data = load_data()
        for p in user["projects"]:
            if now >= p["ready_time"]:
                total_profit += p["profit"]
                p["last_collect"] = now
                p["ready_time"] = now + 86400
        if total_profit > 0:
            update_balance(user_id, total_profit)
            save_data(data)
            await message.reply_text(f"تم جمع أرباح مشاريعك: {total_profit}$")
        else:
            await message.reply_text("لا توجد أرباح جاهزة للجمع حالياً.")
