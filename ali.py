import asyncio
import json
import os
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

# --- BOT TOKEN ---
TOKEN = "8545829633:AAHz6VW55KcjZDKXl3rG2hJ-UzTgCjqHWiY"
bot = Bot(token=TOKEN)
dp = Dispatcher()

# --- JSON DATABASE FILE ---
JSON_DB_FILE = "database.json"


# --- JSON DATABASE FUNCTIONS ---
def load_json_db():
    """JSON database faylini yuklash"""
    if os.path.exists(JSON_DB_FILE):
        try:
            with open(JSON_DB_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {
                "users": [],
                "groups": [],
                "admins": [],
                "ads": [],
                "settings": {"price": 5000}
            }
    return {
        "users": [],
        "groups": [],
        "admins": [],
        "ads": [],
        "settings": {"price": 5000}
    }


def save_json_db(data):
    """JSON database faylini saqlash"""
    with open(JSON_DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# --- JSON DATABASE HELPER FUNCTIONS ---
def get_next_id(items, id_key):
    """Keyingi ID ni olish"""
    if not items:
        return 1
    return max(item.get(id_key, 0) for item in items) + 1


def save_and_sync():
    """JSON database'ni saqlash"""
    global json_db
    save_json_db(json_db)


def get_json_db():
    """JSON database'ni olish"""
    global json_db
    json_db = load_json_db()
    return json_db


# --- DATABASE INITIALIZATION ---
json_db = load_json_db()


# --- ADMIN IDS ---
def get_admin_ids():
    """Admin IDlarni olish"""
    db = load_json_db()
    admin_ids = [7614962801, 8481452700]  # Default admin
    for admin in db.get("admins", []):
        if admin.get("admin_id"):
            try:
                admin_ids.append(int(admin["admin_id"]))
            except:
                pass
    return admin_ids


ADMIN_IDS = get_admin_ids()

# --- ADVERTISE DATA ---
advertise_data = {}


# --- ADMIN PANEL (must be before other handlers) ---
@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    global ADMIN_IDS
    user_id = message.from_user.id
    print(f"[DEBUG] Admin panel so'rovi: user_id={user_id}, ADMIN_IDS={ADMIN_IDS}")

    # Admin IDlarni yangilash
    ADMIN_IDS = get_admin_ids()

    if user_id not in ADMIN_IDS:
        await message.answer(f"Siz admin emassiz.\nSizning ID: {user_id}\nAdmin IDlar: {ADMIN_IDS}")
        return

    try:
        # Statistics from JSON
        db = get_json_db()
        total_users = len(db.get("users", []))
        pending_ads = len([ad for ad in db.get("ads", []) if ad.get("status") == "pending"])
        active_ads = len([ad for ad in db.get("ads", []) if ad.get("status") == "approved"])
        total_groups = len(db.get("groups", []))
        current_price = db.get("settings", {}).get("price", 5000)

        text = (
            "🔐 Admin Panel\n\n"
            f"📊 Statistika:\n"
            f"👥 Foydalanuvchilar: {total_users}\n"
            f"⏳ Kutilayotgan reklamalar: {pending_ads}\n"
            f"✅ Faol reklamalar: {active_ads}\n"
            f"👥 Guruhlar: {total_groups}\n"
            f"💰 Kunlik narx: {current_price} so'm\n\n"
            "📋 Buyruqlar:\n"
            "/addgroup <link> — yangi guruh qo'shish\n"
            "/delgroup <link> — guruhni o'chirish\n"
            "/addadmin <user_id> — yangi admin qo'shish\n"
            "/deladmin <user_id> — adminni o'chirish\n"
            "/setprice <summa> — kunlik narx belgilash\n"
            "/users — foydalanuvchilar ro'yxati\n"
            "/pending — kutilayotgan reklamalar\n"
            "/stats — batafsil statistika\n"
            "/exportdb — database JSON formatida yuklab olish"
        )

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📋 Kutilayotgan reklamalar", callback_data="admin:pending")],
            [InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="admin:users")],
            [InlineKeyboardButton(text="📊 Statistika", callback_data="admin:stats")],
            [InlineKeyboardButton(text="👥 Guruhlar", callback_data="admin:groups")],
            [InlineKeyboardButton(text="🔄 Yangilash", callback_data="admin:refresh")]
        ])

        await message.answer(text, reply_markup=keyboard)
        print(f"Admin panel yuborildi: user_id={user_id}")
    except Exception as e:
        error_msg = f"Xatolik yuz berdi: {str(e)}"
        print(f"Admin panel xatosi: {error_msg}")
        await message.answer(error_msg)
        import traceback
        traceback.print_exc()


# --- START / HELP ---
@dp.message(Command("start"))
async def start(message: types.Message):
    print(f"[DEBUG] Start command: user_id={message.from_user.id}")
    try:
        db = get_json_db()
        groups = db.get("groups", [])
        if not groups:
            await message.answer("Hozircha reklama qilish uchun guruhlar yo'q.")
        else:
            text = "Reklama berish mumkin bo'lgan guruhlar:\n" + "\n".join([g.get("link", "") for g in groups])
            await message.answer(text)
    except Exception as e:
        print(f"[ERROR] Start handler xatosi: {e}")
        import traceback
        traceback.print_exc()
        await message.answer(f"Xatolik yuz berdi: {str(e)}")


@dp.message(Command("help"))
async def help_user(message: types.Message):
    await message.answer("/start — guruhlarni ko'rsatadi\n/advertise — reklama berish\n/admin — admin panel")


# --- ADVERTISE ---
@dp.message(Command("advertise"))
async def advertise(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username or "NoUsername"

    # JSON database'ga foydalanuvchi qo'shish
    db = get_json_db()
    users = db.get("users", [])
    if not any(u.get("user_id") == user_id for u in users):
        users.append({
            "user_id": user_id,
            "username": username,
            "created_at": datetime.now().isoformat()
        })
        db["users"] = users
        save_json_db(db)
        json_db = db

    advertise_data[user_id] = {}
    await message.answer("Reklama matnini yuboring:")


@dp.message()
async def handle_advertise_text(message: types.Message):
    # Ignore commands - bu handler faqat buyruq bo'lmagan xabarlar uchun
    if message.text and message.text.startswith('/'):
        print(f"[DEBUG] Command ignored in handle_advertise_text: {message.text}")
        return

    print(f"[DEBUG] handle_advertise_text: user_id={message.from_user.id}, text={message.text}")

    # ADD GROUP handler uchun forward qilingan xabarlarni qo'llab-quvvatlash
    user_id = message.from_user.id
    if user_id in addgroup_data and addgroup_data[user_id]:
        # Forward qilingan xabar yoki text xabar bo'lishi mumkin
        pass
    elif not message.text and not message.photo and not message.document:
        return

    # --- ADD GROUP HANDLER ---
    if user_id in addgroup_data and addgroup_data[user_id]:
        link = None

        # Forward qilingan xabardan guruh linkini olish
        if message.forward_from_chat and message.forward_from_chat.type in ["group", "supergroup"]:
            chat = message.forward_from_chat
            if chat.username:
                link = f"https://t.me/{chat.username}"
            else:
                # Username bo'lmasa, chat_id dan foydalanish (lekin bu ishlamaydi, shuning uchun xabar yuborish kerak)
                await message.answer("❌ Bu guruhda username yo'q. Iltimos, guruh linkini yuboring.")
                addgroup_data.pop(user_id)
                return

        # Text xabardan link olish
        elif message.text:
            link = message.text.strip()
            # Telegram link entities ni tekshirish
            if message.entities:
                for entity in message.entities:
                    if entity.type == "url" or entity.type == "text_link":
                        link = message.text[entity.offset:entity.offset + entity.length]
                        break

        if not link:
            await message.answer(
                "❌ Iltimos, guruh linkini yuboring yoki guruhdan xabar forward qiling.\n\nMasalan: https://t.me/groupname yoki @groupname")
            addgroup_data.pop(user_id)
            return

        # Link formatini to'g'rilash
        if link.startswith("t.me/"):
            link = "https://" + link
        elif link.startswith("@"):
            link = f"https://t.me/{link[1:]}"

        # Link formatini tekshirish
        if not (link.startswith("https://t.me/") or link.startswith("http://t.me/")):
            await message.answer("❌ Noto'g'ri link format! Masalan: https://t.me/groupname yoki @groupname")
            addgroup_data.pop(user_id)
            return

        db = get_json_db()
        groups = db.get("groups", [])
        if any(g.get("link") == link for g in groups):
            await message.answer(f"❌ Bu guruh allaqachon ro'yxatda: {link}")
            addgroup_data.pop(user_id)
            return

        groups.append({"group_id": get_next_id(groups, "group_id"), "link": link})
        db["groups"] = groups
        save_json_db(db)
        json_db = db
        await message.answer(f"✅ Guruh muvaffaqiyatli qo'shildi!\n\n🔗 Link: {link}")
        addgroup_data.pop(user_id)
        return

    # --- ADVERTISE HANDLER ---
    if user_id not in advertise_data:
        return

    data = advertise_data[user_id]

    # --- TEXT ---
    if 'text' not in data and message.text:
        data['text'] = message.text
        db = get_json_db()
        groups = db.get("groups", [])
        if not groups:
            await message.answer("Hozircha reklama qilish uchun guruhlar yo'q.")
            return

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=g.get("link", ""), callback_data=f"group:{g.get('link', '')}")] for g in groups
        ])
        await message.answer("Qaysi guruhda reklama qilmoqchisiz?", reply_markup=keyboard)
        return

    # --- DAYS ---
    if 'group' in data and 'days' not in data and message.text:
        try:
            days = int(message.text)
            data['days'] = days
        except ValueError:
            await message.answer("Faqat raqam kiriting.")
            return

        db = get_json_db()
        price_per_day = db.get("settings", {}).get("price", 5000)
        total_price = price_per_day * data['days']
        data['price'] = total_price

        await message.answer(
            f"Sizning reklamangiz {data['days']} kun davomida pin qilinadi, to‘lov {total_price} so‘m.\n"
            f"admin bilan boglaning:@SaydoliyS\n"
            f"To‘lov qilganingizdan so‘ng 'Pul o‘tkazildi' deb xabar bering."
        )
        return

    # --- PAYMENT CONFIRM ---
    if message.text and message.text.lower() == "pul o‘tkazildi":
        await message.answer("Iltimos, to‘lov chekini yoki screenshotni yuboring:")
        return

    # --- CHECK PHOTO / DOCUMENT ---
    if message.photo or message.document:
        file_id = message.photo[-1].file_id if message.photo else message.document.file_id
        db = get_json_db()
        ads = db.get("ads", [])
        new_ad = {
            "ad_id": get_next_id(ads, "ad_id"),
            "user_id": user_id,
            "group_link": data['group'],
            "text": data['text'],
            "days": data['days'],
            "price": data['price'],
            "status": "pending",
            "check_photo": file_id,
            "start_time": None,
            "end_time": None
        }
        ads.append(new_ad)
        db["ads"] = ads
        save_json_db(db)
        json_db = db

        for admin_id in ADMIN_IDS:
            keyboard = InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"approve:{user_id}"),
                InlineKeyboardButton(text="❌ Rad etish", callback_data=f"reject:{user_id}")
            ]])
            await bot.send_photo(admin_id, file_id, caption=f"Foydalanuvchi {user_id} reklama berishni xohlaydi.",
                                 reply_markup=keyboard)

        await message.answer("Chek adminga yuborildi. Tasdiqlashni kuting.")
        advertise_data.pop(user_id)


# --- SELECT GROUP ---
@dp.callback_query(F.data.startswith("group:"))
async def select_group(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    group_link = callback.data.split(":")[1]
    advertise_data[user_id]['group'] = group_link
    await callback.message.answer("Reklama davomiyligini kunlarda kiriting (masalan: 1, 2, 3):")


# --- ADMIN APPROVE / REJECT ---
@dp.callback_query(F.data.startswith("approve:"))
async def approve_ad(callback: types.CallbackQuery):
    user_id = int(callback.data.split(":")[1])
    db = get_json_db()
    ads = db.get("ads", [])

    # Pending reklamani topish
    ad = None
    for a in ads:
        if a.get("user_id") == user_id and a.get("status") == "pending":
            ad = a
            break

    if not ad:
        await callback.message.answer("Reklama topilmadi.")
        return

    ad_id = ad.get("ad_id")
    group_link = ad.get("group_link")
    text = ad.get("text")
    days = ad.get("days")

    try:
        sent = await bot.send_message(group_link, text)
        await bot.pin_chat_message(group_link, sent.message_id)
    except Exception as e:
        await callback.message.answer(f"Guruhga reklama yuborilmadi: {e}")
        return

    start_time = datetime.now().isoformat()
    end_time = (datetime.now() + timedelta(days=days)).isoformat()

    # JSON database'da yangilash
    for i, a in enumerate(ads):
        if a.get("ad_id") == ad_id:
            ads[i]["status"] = "approved"
            ads[i]["start_time"] = start_time
            ads[i]["end_time"] = end_time
            break

    db["ads"] = ads
    save_json_db(db)
    json_db = db
    await callback.message.answer("Reklama tasdiqlandi va guruhga yuborildi.")


@dp.callback_query(F.data.startswith("reject:"))
async def reject_ad(callback: types.CallbackQuery):
    user_id = int(callback.data.split(":")[1])
    db = get_json_db()
    ads = db.get("ads", [])

    # Pending reklamalarni rad etish
    for i, a in enumerate(ads):
        if a.get("user_id") == user_id and a.get("status") == "pending":
            ads[i]["status"] = "rejected"

    db["ads"] = ads
    save_json_db(db)
    json_db = db
    await callback.message.answer("Reklama rad etildi.")
    await bot.send_message(user_id,
                           "Sizning reklamangiz rad etildi. Pul qaytarilishi yoki boshqa ko'rsatmalarni admin bilan kelishib oling.")


# --- DELGROUP CALLBACK ---
@dp.callback_query(F.data.startswith("delgroup:"))
async def del_group_callback(callback: types.CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Siz admin emassiz.", show_alert=True)
        return

    link = callback.data.split(":", 1)[1]
    db = get_json_db()
    groups = db.get("groups", [])
    db["groups"] = [g for g in groups if g.get("link") != link]
    save_json_db(db)
    json_db = db
    await callback.message.edit_text(f"✅ Guruh muvaffaqiyatli o'chirildi!\n\n🔗 Link: {link}")
    await callback.answer("Guruh o'chirildi!")


# --- ADD GROUP DATA ---
addgroup_data = {}


# --- ADD / DEL GROUP ---
@dp.message(Command("addgroup"))
async def add_group(message: types.Message):
    print(f"[DEBUG] ========== addgroup handler chaqirildi ==========")
    try:
        global ADMIN_IDS
        user_id = message.from_user.id
        print(f"[DEBUG] addgroup handler: user_id={user_id}, ADMIN_IDS={ADMIN_IDS}")

        # Admin IDlarni yangilash
        ADMIN_IDS = get_admin_ids()
        print(f"[DEBUG] Yangilangan ADMIN_IDS: {ADMIN_IDS}")

        if user_id not in ADMIN_IDS:
            print(f"[DEBUG] User {user_id} admin emas!")
            await message.answer("Siz admin emassiz.")
            return

        print(f"[DEBUG] User {user_id} admin, davom etamiz...")

        args = message.text.split(maxsplit=1)
        if len(args) >= 2:
            # Link buyruq bilan birga yuborilgan
            link = args[1].strip()
            # Telegram link entities ni tekshirish
            if message.entities:
                for entity in message.entities:
                    if entity.type == "url" or entity.type == "text_link":
                        link = message.text[entity.offset:entity.offset + entity.length]
                        break

            # Link formatini to'g'rilash
            if link.startswith("t.me/"):
                link = "https://" + link

            db = get_json_db()
            groups = db.get("groups", [])
            if any(g.get("link") == link for g in groups):
                await message.answer(f"❌ Bu guruh allaqachon ro'yxatda: {link}")
                return

            groups.append({"group_id": get_next_id(groups, "group_id"), "link": link})
            db["groups"] = groups
            save_json_db(db)
            json_db = db
            await message.answer(f"✅ Guruh muvaffaqiyatli qo'shildi!\n\n🔗 Link: {link}")
        else:
            # Link keyinroq yuboriladi
            addgroup_data[message.from_user.id] = True
            await message.answer("Qanday guruhni ro'yxatga qo'shmoqchisiz?")
    except Exception as e:
        print(f"[ERROR] addgroup handler xatosi: {e}")
        import traceback
        traceback.print_exc()
        await message.answer(f"Xatolik yuz berdi: {str(e)}")


@dp.message(Command("delgroup"))
async def del_group(message: types.Message):
    global ADMIN_IDS
    print(f"[DEBUG] delgroup handler: user_id={message.from_user.id}")
    ADMIN_IDS = get_admin_ids()
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("Siz admin emassiz.")
        return

    args = message.text.split(maxsplit=1)
    if len(args) >= 2:
        # Link buyruq bilan birga yuborilgan
        link = args[1].strip()
        # Telegram link entities ni tekshirish
        if message.entities:
            for entity in message.entities:
                if entity.type == "url" or entity.type == "text_link":
                    link = message.text[entity.offset:entity.offset + entity.length]

        db = get_json_db()
        groups = db.get("groups", [])
        if not any(g.get("link") == link for g in groups):
            await message.answer(f"❌ Bu guruh ro'yxatda topilmadi: {link}")
            return

        db["groups"] = [g for g in groups if g.get("link") != link]
        save_json_db(db)
        json_db = db
        await message.answer(f"✅ Guruh muvaffaqiyatli o'chirildi!\n\n🔗 Link: {link}")
    else:
        # Link keyinroq yuboriladi
        db = get_json_db()
        groups = db.get("groups", [])
        if not groups:
            await message.answer("❌ Ro'yxatda guruhlar yo'q.")
            return

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=g.get("link", ""), callback_data=f"delgroup:{g.get('link', '')}")] for g in
            groups
        ])
        await message.answer("🗑️ O'chirish uchun guruhni tanlang:", reply_markup=keyboard)


# --- ADD / DEL ADMIN ---
@dp.message(Command("addadmin"))
async def add_admin(message: types.Message):
    global ADMIN_IDS
    print(f"[DEBUG] addadmin handler: user_id={message.from_user.id}")
    ADMIN_IDS = get_admin_ids()
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("Siz admin emassiz.")
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2 or not args[1].isdigit():
        await message.answer("❌ Iltimos, user_id kiriting:\n\n📝 Masalan: /addadmin 123456789")
        return

    new_admin = int(args[1])

    # O'zini o'zi admin qilishni oldini olish
    if new_admin == message.from_user.id:
        await message.answer("❌ O'zingizni admin qila olmaysiz!")
        return

    # Admin allaqachon mavjudligini tekshirish
    db = get_json_db()
    admins = db.get("admins", [])
    if any(a.get("admin_id") == new_admin for a in admins):
        await message.answer(f"⚠️ Bu foydalanuvchi allaqachon admin: {new_admin}")
        return

    admins.append({"admin_id": new_admin})
    db["admins"] = admins
    if new_admin not in ADMIN_IDS:
        ADMIN_IDS.append(new_admin)
    save_json_db(db)
    json_db = db
    await message.answer(f"✅ Yangi admin muvaffaqiyatli qo'shildi!\n\n👤 Admin ID: {new_admin}")


@dp.message(Command("deladmin"))
async def del_admin(message: types.Message):
    global ADMIN_IDS
    print(f"[DEBUG] deladmin handler: user_id={message.from_user.id}")
    ADMIN_IDS = get_admin_ids()
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("Siz admin emassiz.")
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2 or not args[1].isdigit():
        await message.answer("❌ Iltimos, user_id kiriting:\n\n📝 Masalan: /deladmin 123456789")
        return

    remove_admin = int(args[1])

    # O'zini o'zi o'chirishni oldini olish
    if remove_admin == message.from_user.id:
        await message.answer("❌ O'zingizni adminlikdan olib tashlay olmaysiz!")
        return

    db = get_json_db()
    admins = db.get("admins", [])
    if not any(a.get("admin_id") == remove_admin for a in admins):
        await message.answer(f"❌ Bu foydalanuvchi admin emas: {remove_admin}")
        return

    db["admins"] = [a for a in admins if a.get("admin_id") != remove_admin]
    if remove_admin in ADMIN_IDS:
        ADMIN_IDS.remove(remove_admin)
    save_json_db(db)
    json_db = db
    await message.answer(f"✅ Admin muvaffaqiyatli o'chirildi!\n\n👤 Admin ID: {remove_admin}")


# --- SET PRICE ---
@dp.message(Command("setprice"))
async def set_price(message: types.Message):
    global ADMIN_IDS
    print(f"[DEBUG] setprice handler: user_id={message.from_user.id}")
    ADMIN_IDS = get_admin_ids()
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("Siz admin emassiz.")
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2 or not args[1].isdigit():
        await message.answer("❌ Iltimos, raqam kiriting:\n\n📝 Masalan: /setprice 5000")
        return

    price = int(args[1])

    if price <= 0:
        await message.answer("❌ Narx 0 dan katta bo'lishi kerak!")
        return

    db = get_json_db()
    if "settings" not in db:
        db["settings"] = {}
    db["settings"]["price"] = price
    save_json_db(db)
    json_db = db
    await message.answer(f"✅ Kunlik narx muvaffaqiyatli belgilandi!\n\n💰 Narx: {price:,} so'm")


# --- USERS LIST ---
@dp.message(Command("users"))
async def list_users(message: types.Message):
    global ADMIN_IDS
    print(f"[DEBUG] users handler: user_id={message.from_user.id}")
    ADMIN_IDS = get_admin_ids()
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("Siz admin emassiz.")
        return

    db = get_json_db()
    users = db.get("users", [])
    if not users:
        await message.answer("Foydalanuvchilar topilmadi.")
        return

    # JSON formatida tayyorlash (allaqachon JSON formatida)
    users_json = users.copy()

    # JSON faylga saqlash
    json_filename = f"users_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(json_filename, 'w', encoding='utf-8') as f:
        json.dump(users_json, f, ensure_ascii=False, indent=2)

    # Matn formatida ko'rsatish
    text = f"👥 Foydalanuvchilar: {len(users)}\n\n"
    for i, user in enumerate(users[:20], 1):  # Birinchi 20 tasini ko'rsatish
        text += f"{i}. {user.get('username', 'NoUsername')} ({user.get('user_id')}) — {user.get('created_at', '')[:10]}\n"

    if len(users) > 20:
        text += f"\n... va yana {len(users) - 20} ta foydalanuvchi"

    text += f"\n\n📄 JSON fayl: {json_filename}"

    # JSON faylni yuborish
    try:
        with open(json_filename, 'rb') as f:
            await message.answer_document(
                types.FSInputFile(json_filename, filename=json_filename),
                caption=text
            )
    except Exception as e:
        await message.answer(f"{text}\n\n❌ JSON fayl yuborilmadi: {str(e)}")

    # JSON faylni o'chirish (ixtiyoriy, agar saqlab qolish kerak bo'lsa, o'chirishni olib tashlang)
    # os.remove(json_filename)


# --- PENDING ADS ---
@dp.message(Command("pending"))
async def pending_ads(message: types.Message):
    global ADMIN_IDS
    print(f"[DEBUG] pending handler: user_id={message.from_user.id}")
    ADMIN_IDS = get_admin_ids()
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("Siz admin emassiz.")
        return

    db = get_json_db()
    ads = [ad for ad in db.get("ads", []) if ad.get("status") == "pending"]
    ads.sort(key=lambda x: x.get("ad_id", 0), reverse=True)

    if not ads:
        await message.answer("✅ Kutilayotgan reklamalar yo'q.")
        return

    await message.answer(f"⏳ Kutilayotgan reklamalar: {len(ads)} ta\n\n")

    for ad in ads:
        ad_id = ad.get("ad_id")
        user_id = ad.get("user_id")
        group_link = ad.get("group_link")
        text = ad.get("text")
        days = ad.get("days")
        price = ad.get("price")
        check_photo = ad.get("check_photo")
        caption = (
            f"🆔 Reklama ID: {ad_id}\n"
            f"👤 Foydalanuvchi ID: {user_id}\n"
            f"👥 Guruh: {group_link}\n"
            f"📝 Matn: {text[:150]}{'...' if len(text) > 150 else ''}\n"
            f"📅 Kunlar: {days}\n"
            f"💰 Narx: {price:,} so'm"
        )
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"approve:{user_id}"),
            InlineKeyboardButton(text="❌ Rad etish", callback_data=f"reject:{user_id}")
        ]])
        if check_photo:
            try:
                await bot.send_photo(message.from_user.id, check_photo, caption=caption, reply_markup=keyboard)
            except:
                await message.answer(f"{caption}\n\n📎 Rasm yuborilmadi", reply_markup=keyboard)
        else:
            await message.answer(caption, reply_markup=keyboard)


# --- STATS ---
@dp.message(Command("stats"))
async def stats(message: types.Message):
    global ADMIN_IDS
    print(f"[DEBUG] stats handler: user_id={message.from_user.id}")
    ADMIN_IDS = get_admin_ids()
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("Siz admin emassiz.")
        return

    db = get_json_db()
    total_users = len(db.get("users", []))
    ads = db.get("ads", [])
    total_ads = len(ads)
    pending_ads = len([a for a in ads if a.get("status") == "pending"])
    approved_ads = len([a for a in ads if a.get("status") == "approved"])
    rejected_ads = len([a for a in ads if a.get("status") == "rejected"])
    finished_ads = len([a for a in ads if a.get("status") == "finished"])
    total_revenue = sum(a.get("price", 0) for a in ads if a.get("status") == "approved")
    total_groups = len(db.get("groups", []))

    text = (
        "📊 Batafsil Statistika\n\n"
        f"👥 Foydalanuvchilar: {total_users}\n"
        f"👥 Guruhlar: {total_groups}\n\n"
        f"📢 Reklamalar:\n"
        f"📊 Jami: {total_ads}\n"
        f"⏳ Kutilayotgan: {pending_ads}\n"
        f"✅ Tasdiqlangan: {approved_ads}\n"
        f"❌ Rad etilgan: {rejected_ads}\n"
        f"✅ Tugagan: {finished_ads}\n\n"
        f"💰 Jami daromad: {total_revenue:,} so'm"
    )
    await message.answer(text)


# --- EXPORT DATABASE ---
@dp.message(Command("exportdb"))
async def export_database(message: types.Message):
    global ADMIN_IDS
    print(f"[DEBUG] exportdb handler: user_id={message.from_user.id}")
    ADMIN_IDS = get_admin_ids()
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("Siz admin emassiz.")
        return

    # JSON database faylini yuborish
    if os.path.exists(JSON_DB_FILE):
        try:
            filename = f"database_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            # Nusxa olish
            with open(JSON_DB_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)

            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            text = (
                f"📄 Database JSON formatida\n\n"
                f"📊 Ma'lumotlar:\n"
                f"👥 Foydalanuvchilar: {len(data.get('users', []))}\n"
                f"👥 Guruhlar: {len(data.get('groups', []))}\n"
                f"👤 Adminlar: {len(data.get('admins', []))}\n"
                f"📢 Reklamalar: {len(data.get('ads', []))}\n"
                f"💰 Narx: {data.get('settings', {}).get('price', 5000)} so'm"
            )

            await message.answer_document(
                types.FSInputFile(filename, filename=filename),
                caption=text
            )

            # Nusxa faylni o'chirish
            os.remove(filename)
        except Exception as e:
            await message.answer(f"❌ Xatolik: {str(e)}")
    else:
        await message.answer("❌ JSON database fayli topilmadi. Avval ma'lumotlar yaratilishi kerak.")


# --- ADMIN PANEL CALLBACKS ---
@dp.callback_query(F.data.startswith("admin:"))
async def admin_callback(callback: types.CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Siz admin emassiz.", show_alert=True)
        return

    action = callback.data.split(":")[1]

    if action == "pending":
        db = get_json_db()
        ads = [ad for ad in db.get("ads", []) if ad.get("status") == "pending"]
        if not ads:
            await callback.message.answer("Kutilayotgan reklamalar yo'q.")
            await callback.answer()
            return

        for ad in ads:
            ad_id = ad.get("ad_id")
            user_id = ad.get("user_id")
            group_link = ad.get("group_link")
            text = ad.get("text")
            days = ad.get("days")
            price = ad.get("price")
            check_photo = ad.get("check_photo")
            caption = (
                f"🆔 Reklama ID: {ad_id}\n"
                f"👤 Foydalanuvchi: {user_id}\n"
                f"👥 Guruh: {group_link}\n"
                f"📝 Matn: {text[:100]}...\n"
                f"📅 Kunlar: {days}\n"
                f"💰 Narx: {price} so'm"
            )
            keyboard = InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"approve:{user_id}"),
                InlineKeyboardButton(text="❌ Rad etish", callback_data=f"reject:{user_id}")
            ]])
            if check_photo:
                await bot.send_photo(callback.from_user.id, check_photo, caption=caption, reply_markup=keyboard)
            else:
                await callback.message.answer(caption, reply_markup=keyboard)
        await callback.answer()

    elif action == "users":
        db = get_json_db()
        users = db.get("users", [])[:50]
        if not users:
            await callback.message.answer("Foydalanuvchilar topilmadi.")
            await callback.answer()
            return
        text = "👥 Foydalanuvchilar:\n\n" + "\n".join(
            [f"• {u.get('username', 'NoUsername')} ({u.get('user_id')}) — {u.get('created_at', '')[:10]}" for u in
             users])
        await callback.message.answer(text)
        await callback.answer()

    elif action == "stats":
        db = get_json_db()
        total_users = len(db.get("users", []))
        ads = db.get("ads", [])
        total_ads = len(ads)
        pending_ads = len([a for a in ads if a.get("status") == "pending"])
        approved_ads = len([a for a in ads if a.get("status") == "approved"])
        total_revenue = sum(a.get("price", 0) for a in ads if a.get("status") == "approved")
        total_groups = len(db.get("groups", []))

        text = (
            "📊 **Batafsil Statistika**\n\n"
            f"👥 Foydalanuvchilar: {total_users}\n"
            f"👥 Guruhlar: {total_groups}\n"
            f"📊 Jami reklamalar: {total_ads}\n"
            f"⏳ Kutilayotgan: {pending_ads}\n"
            f"✅ Tasdiqlangan: {approved_ads}\n"
            f"💰 Jami daromad: {total_revenue} so'm"
        )
        await callback.message.answer(text)
        await callback.answer()

    elif action == "groups":
        db = get_json_db()
        groups = db.get("groups", [])
        if not groups:
            await callback.message.answer("Guruhlar topilmadi.")
            await callback.answer()
            return
        text = "👥 Guruhlar:\n\n" + "\n".join([f"• {g.get('link', '')}" for g in groups])
        await callback.message.answer(text)
        await callback.answer()

    elif action == "refresh":
        # Refresh admin panel
        db = get_json_db()
        total_users = len(db.get("users", []))
        ads = db.get("ads", [])
        pending_ads = len([a for a in ads if a.get("status") == "pending"])
        active_ads = len([a for a in ads if a.get("status") == "approved"])
        total_groups = len(db.get("groups", []))
        current_price = db.get("settings", {}).get("price", 5000)

        text = (
            "🔐 **Admin Panel**\n\n"
            f"📊 **Statistika:**\n"
            f"👥 Foydalanuvchilar: {total_users}\n"
            f"⏳ Kutilayotgan reklamalar: {pending_ads}\n"
            f"✅ Faol reklamalar: {active_ads}\n"
            f"👥 Guruhlar: {total_groups}\n"
            f"💰 Kunlik narx: {current_price} so'm\n\n"
            "**Buyruqlar:**\n"
            "/addgroup <link> — yangi guruh qo'shish\n"
            "/delgroup <link> — guruhni o'chirish\n"
            "/addadmin <user_id> — yangi admin qo'shish\n"
            "/deladmin <user_id> — adminni o'chirish\n"
            "/setprice <summa> — kunlik narx belgilash\n"
            "/users — foydalanuvchilar ro'yxati\n"
            "/pending — kutilayotgan reklamalar\n"
            "/stats — batafsil statistika"
        )

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📋 Kutilayotgan reklamalar", callback_data="admin:pending")],
            [InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="admin:users")],
            [InlineKeyboardButton(text="📊 Statistika", callback_data="admin:stats")],
            [InlineKeyboardButton(text="👥 Guruhlar", callback_data="admin:groups")],
            [InlineKeyboardButton(text="🔄 Yangilash", callback_data="admin:refresh")]
        ])

        await callback.message.edit_text(text, reply_markup=keyboard)
        await callback.answer("Yangilandi!")


# --- AUTO UNPIN ---
async def check_ads():
    while True:
        now = datetime.now()
        db = get_json_db()
        ads = [ad for ad in db.get("ads", []) if ad.get("status") == "approved"]

        for ad in ads:
            ad_id = ad.get("ad_id")
            group_link = ad.get("group_link")
            end_time = ad.get("end_time")
            user_id = ad.get("user_id")

            if end_time and datetime.fromisoformat(end_time) <= now:
                try:
                    await bot.unpin_all_chat_messages(group_link)
                except:
                    pass

                # JSON database'da statusni yangilash
                for i, a in enumerate(db.get("ads", [])):
                    if a.get("ad_id") == ad_id:
                        db["ads"][i]["status"] = "finished"
                        break

                save_json_db(db)
                json_db = db

                await bot.send_message(user_id, "Sizning reklamangiz muddati tugadi.")
        await asyncio.sleep(3600)


# --- MAIN ---
async def main():
    print("=" * 50)
    print("Bot ishga tushmoqda...")
    print(f"Adminlar soni: {len(ADMIN_IDS)}")
    print(f"Admin IDlar: {ADMIN_IDS}")
    print("=" * 50)

    # Bot tokenini tekshirish
    try:
        bot_info = await bot.get_me()
        print(f"Bot ism: {bot_info.first_name}")
        print(f"Bot username: @{bot_info.username}")
        print("Bot token to'g'ri!")
    except Exception as e:
        print(f"❌ Bot token xatosi: {e}")
        return

    asyncio.create_task(check_ads())
    print("Bot ishlamoqda. Xabarlarni kutmoqda...")
    print("=" * 50)
    await dp.start_polling(bot, skip_updates=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot to'xtatildi.")
    except Exception as e:
        print(f"Xatolik: {e}")
        import traceback

        traceback.print_exc()
