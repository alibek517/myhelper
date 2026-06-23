import os
import sys
import logging
import asyncio
from telethon import TelegramClient, events, functions
from dotenv import load_dotenv
from google import genai


# Database import
from database import init_db, get_user_state, set_user_state, is_excluded, get_user_data, set_user_offline_reply_date


# Loglarni sozlash
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# .env faylini yuklash
load_dotenv()

API_ID = os.getenv("API_ID")
API_HASH = os.getenv("API_HASH")
PHONE_NUMBER = os.getenv("PHONE_NUMBER", "+998937078047")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "me")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Qiymatlardagi bo'shliqlar yoki \r belgilarini tozalash (Windows uchun muhim)
if API_ID:
    API_ID = API_ID.strip()
if API_HASH:
    API_HASH = API_HASH.strip()
if PHONE_NUMBER:
    PHONE_NUMBER = PHONE_NUMBER.strip()
if ADMIN_CHAT_ID:
    ADMIN_CHAT_ID = ADMIN_CHAT_ID.strip()
ai_client = None
if GEMINI_API_KEY:
    GEMINI_API_KEY = GEMINI_API_KEY.strip()
    ai_client = genai.Client(api_key=GEMINI_API_KEY)
else:
    logger.warning("DIQQAT: GEMINI_API_KEY .env faylida ko'rsatilmagan. Sun'iy intellekt (AI) javob berish tizimi o'chirilgan.")




if not API_ID or not API_HASH:
    logger.error("Xatolik: API_ID yoki API_HASH .env faylida ko'rsatilmagan!")
    print("\n[DIQQAT] Iltimos, oldin .env faylini ochib, API_ID va API_HASH qiymatlarini kiriting!\n")
    sys.exit(1)

# Telethon clientini yaratish (Anti-spam bloklarini chetlab o'tish uchun rasmiy mijoz sozlamalarini taqlid qilamiz)
client = TelegramClient(
    'userbot_session',
    int(API_ID),
    API_HASH,
    device_model="Windows 10 Pro",
    system_version="10.0.19045",
    app_version="4.16.8 x64",
    lang_code="uz",
    system_lang_code="uz-UZ"
)


# Bir vaqtda bir xil foydalanuvchiga ikki marta javob yozishni oldini olish uchun
processing_users = set()
last_admin_replies = {}  # user_id -> timestamp (admin faol suhbatini aniqlash uchun)

# Bot xabarlari (Zaxira uchun)
NEW_CLIENT_GREETING = (
    "Assalomu alaykum! \"Komilboyev Alibekning\" virtual yordamchisiga xush kelibsiz. 😊\n"
    "Sizga qanday yordam bera olaman?"
)
NEW_CLIENT_OFFLINE = (
    "🔔 Hurmatli mijoz!\n\n"
    "Adminimiz hozirda oflayn holatda.\n"
    "Iltimos, biroz kuting. 5–10 daqiqa ichida sizga javob beramiz."
)
KNOWN_CONTACT_OFFLINE = (
    "🤖 Assalomu alaykum!\n"
    "Adminimiz hozirda oflayn holatda.\n"
    "Iltimos, biroz kuting. 5–10 daqiqa ichida sizga javob beradi."
)

async def set_offline():
    """Profil holatini 'offline' ga o'tkazish."""
    try:
        await client(functions.account.UpdateStatusRequest(offline=True))
    except Exception as e:
        logger.error(f"Offline holatni o'rnatishda xatolik: {e}")

async def offline_daemon():
    """Har 10 soniyada profil holatini 'offline' qilib turuvchi fon rejimi."""
    while True:
        try:
            if client.is_connected() and await client.is_user_authorized():
                await set_offline()
        except Exception:
            pass
        await asyncio.sleep(10)

async def get_ai_response(question: str) -> str:
    """Gemini AI orqali mijoz savoliga knowledge.txt asosida yoki umumiy bilim bilan javob olish."""
    if not ai_client:
        return None
    
    try:
        # Knowledge base matnini o'qish
        knowledge_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "knowledge.txt")
        if not os.path.exists(knowledge_path):
            logger.error("Xatolik: knowledge.txt fayli topilmadi!")
            return None
            
        with open(knowledge_path, "r", encoding="utf-8") as f:
            knowledge_content = f.read()
        
        prompt = f"""Siz Telegram userboti uchun aqlli yordamchisiz.
Mijozning savollariga o'zbek tilida, muloyim va chiroyli javob bering.

Javob berishda quyidagi ma'lumotlar bazasiga tayaning:
[MA'LUMOTLAR BAZASI]
{knowledge_content}

[QOIDALAR]
1. Agar savolga javob ma'lumotlar bazasida bo'lsa, o'sha ma'lumotlardan foydalanib aniq javob bering.
2. Agar savol umumiy mavzuda bo'lsa (masalan: salomlashish, ob-havo, vaqt, umumiy ma'lumotlar va hk) va ma'lumotlar bazasida bo'lmasa, o'zingizning umumiy bilimingizdan foydalanib muloyim va to'liq javob bering.
3. Agar savol faqat shaxsan admin tomonidan hal qilinishi kerak bo'lsa, mijozga admin tez orada javob berishini muloyimlik bilan tushuntiring.
4. Javobingiz qisqa, samimiy va aniq bo'lsin.

[MIJOZNING XABARI]
{question}"""

        # Model nomlari: birinchi gemini-flash-latest (Gemini 1.5 Flash, limiti eng katta model), keyin gemini-2.0-flash va gemini-2.5-flash
        models_to_try = ['gemini-flash-latest', 'gemini-2.0-flash', 'gemini-2.5-flash']
        
        for model_name in models_to_try:
            try:
                logger.info(f"AI so'rov yuborilmoqda: Model={model_name}")
                response = await ai_client.aio.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                reply_text = response.text.strip()
                logger.info(f"AI javob berdi. Model={model_name}, Savol: '{question}' -> Javob: '{reply_text}'")
                return reply_text
            except Exception as api_err:
                logger.warning(f"AI so'rovda xatolik (Model={model_name}): {api_err}")
                
                # Agar xatolik 429 (Resource Exhausted / Quota Limit) bo'lsa, qayta urinmaymiz, darhol keyingi modelga o'tamiz
                if "429" in str(api_err) or "RESOURCE_EXHAUSTED" in str(api_err):
                    logger.info(f"Model {model_name} limiti tugagan (429). Keyingi modelga o'tilmoqda...")
                    continue
                
                # Boshqa vaqtinchalik xatoliklar (503 va hk) uchun 1 marta qayta urinib ko'ramiz
                logger.info(f"Model {model_name} uchun 2 soniyadan keyin qayta urinib ko'riladi...")
                await asyncio.sleep(2)
                try:
                    logger.info(f"AI qayta so'rov yuborilmoqda: Model={model_name}")
                    response = await ai_client.aio.models.generate_content(
                        model=model_name,
                        contents=prompt,
                    )
                    reply_text = response.text.strip()
                    logger.info(f"AI javob berdi (Qayta urinish). Model={model_name}, Savol: '{question}' -> Javob: '{reply_text}'")
                    return reply_text
                except Exception as retry_err:
                    logger.warning(f"AI qayta so'rovda ham xatolik (Model={model_name}): {retry_err}")
            
            logger.warning(f"Model {model_name} orqali bog'lanib bo'lmadi, keyingi modelga o'tiladi.")
            
        logger.error("Barcha AI modellari band yoki ulanib bo'lmadi.")
        return None
        
    except Exception as e:
        logger.error(f"AI javobini olishda umumiy xatolik yuz berdi: {e}")
        return None

@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def incoming_message_handler(event):
    # Agar xabar yuboruvchi bot bo'lsa, e'tiborsiz qoldiramiz
    sender = await event.get_sender()
    if not sender or getattr(sender, 'bot', False):
        return

    user_id = sender.id
    username = getattr(sender, 'username', '')
    first_name = getattr(sender, 'first_name', '')
    last_name = getattr(sender, 'last_name', '')

    # Ism bo'sh bo'lsa, to'ldiramiz
    first_name = first_name or ''
    last_name = last_name or ''

    # Agar foydalanuvchi hozirda qayta ishlanayotgan bo'lsa, kutib turamiz yoki e'tiborsiz qoldiramiz
    if user_id in processing_users:
        return

    # Admin faol suhbatlashayotgan bo'lsa (oxirgi 5 daqiqada admin yozgan bo'lsa), bot javob yozmaydi
    import time
    if user_id in last_admin_replies and time.time() - last_admin_replies[user_id] < 300:
        logger.info(f"Admin faol suhbatda ({user_id}). Bot javob bermaydi.")
        return

    # Foydalanuvchi ma'lumotlarini bazadan tekshiramiz
    user_data = get_user_data(user_id)
    state = user_data["state"] if user_data else None
    last_offline_date = user_data["last_offline_reply_date"] if user_data else None

    import datetime
    today_str = datetime.date.today().isoformat()

    processing_users.add(user_id)
    try:
        # 1. AI orqali javob berishni urinib ko'ramiz (faqat AI yoqilgan bo'lsa - state != MANUAL)
        if state != "MANUAL" and event.text:
            ai_reply = await get_ai_response(event.text)
            if ai_reply:
                # Mijozga javob qaytaramiz
                await event.reply(ai_reply)
                
                # Yangi mijoz birinchi marta yozganda state'ni NOTIFIED qilamiz (agar u None bo'lsa)
                is_first_msg = False
                if state is None:
                    # Tarixni tekshiramiz, haqiqatdan ham yangi mijozligini bilish uchun
                    has_chatted = False
                    async for msg in client.iter_messages(event.chat_id, limit=20):
                        if msg.out:
                            has_chatted = True
                            break
                    
                    if not has_chatted:
                        is_first_msg = True
                        set_user_state(user_id, "NOTIFIED", username, first_name, last_name)
                    else:
                        set_user_state(user_id, "MANUAL", username, first_name, last_name)

                # Barcha yozishmalarni (savol-javoblarni) adminga Saved Messages'ga yuboramiz
                try:
                    username_str = f"@{username}" if username else "mavjud emas"
                    client_link = f"tg://user?id={user_id}"
                    
                    if is_first_msg:
                        title = "🚨 **Yangi mijoz bog'landi! (AI javob berdi)**"
                    else:
                        title = "💬 **AI Suhbat Qaydi**"

                    chat_log = (
                        f"{title}\n\n"
                        f"👤 **Mijoz:** {first_name} {last_name} ({username_str} | `{user_id}`)\n"
                        f"📩 **Mijoz xabari:** {event.text}\n"
                        f"🤖 **AI Javobi:** {ai_reply}\n\n"
                        f"🔗 [Mijoz profili]({client_link})"
                    )
                    
                    target_admin = ADMIN_CHAT_ID
                    if ADMIN_CHAT_ID.isdigit():
                        target_admin = int(ADMIN_CHAT_ID)
                    
                    await client.send_message(target_admin, chat_log)
                except Exception as admin_err:
                    logger.error(f"Adminga log yuborishda xatolik: {admin_err}")
                
                return

        # 2. Agar AI xatolik yuz berib ishlamay qolsa (zaxira oflayn zanjiri):
        if state == "NOTIFIED":
            return

        if state is None:
            logger.info(f"Yangi foydalanuvchi tekshirilmoqda (AI zaxira): {user_id} ({first_name} {last_name})")
            has_chatted = False
            async for msg in client.iter_messages(event.chat_id, limit=20):
                if msg.out:
                    has_chatted = True
                    break
            
            if has_chatted:
                logger.info(f"Tanish foydalanuvchi aniqlandi (AI zaxira): {user_id}. MANUAL qilib saqlanadi.")
                await event.reply(KNOWN_CONTACT_OFFLINE)
                set_user_offline_reply_date(user_id, today_str, state="MANUAL", username=username, first_name=first_name, last_name=last_name)
            else:
                await event.reply(NEW_CLIENT_GREETING)
                set_user_state(user_id, "GREETED", username, first_name, last_name)

        elif state == "GREETED":
            await event.reply(NEW_CLIENT_OFFLINE)
            set_user_state(user_id, "NOTIFIED", username, first_name, last_name)
            try:
                username_str = f"@{username}" if username else "mavjud emas"
                client_link = f"tg://user?id={user_id}"
                admin_notification = (
                    f"🚨 **Yangi mijoz yozdi!**\n\n"
                    f"👤 **Ismi:** {first_name} {last_name}\n"
                    f"💬 **Username:** {username_str}\n"
                    f"🆔 **ID:** `{user_id}`\n"
                    f"🔗 **Profil havolasi:** [Mijoz profili]({client_link})\n\n"
                    f"📝 **Mijoz xabari:** {event.text or '[Media/Stiker]'}"
                )
                target_admin = ADMIN_CHAT_ID
                if ADMIN_CHAT_ID.isdigit():
                    target_admin = int(ADMIN_CHAT_ID)
                await client.send_message(target_admin, admin_notification)
            except Exception as admin_err:
                logger.error(f"Adminga xabarnoma yuborishda xatolik: {admin_err}")

        elif state == "MANUAL":
            if last_offline_date != today_str:
                await event.reply(KNOWN_CONTACT_OFFLINE)
                set_user_offline_reply_date(user_id, today_str, state="MANUAL", username=username, first_name=first_name, last_name=last_name)

    except Exception as e:
        logger.error(f"Xabar qayta ishlashda xatolik yuz berdi: {e}")
    finally:
        processing_users.discard(user_id)
        # Har qanday holatda ham javob yozishimiz bilan darhol offline holatga qaytaramiz
        await set_offline()


@client.on(events.NewMessage(outgoing=True, func=lambda e: e.is_private))
async def outgoing_message_handler(event):
    # Agar biz (admin) o'zimiz shaxsiy chatda kimgadir xabar yozsak,
    # u foydalanuvchini avtomatik MANUAL holatiga o'tkazamiz,
    # shunda bot unga xalaqit bermaydi.
    chat_id = event.chat_id
    
    # Guruhlar yoki kanallarni chetlab o'tamiz
    try:
        entity = await client.get_entity(chat_id)
        if hasattr(entity, 'bot') and entity.bot:
            return
        
        # Faqat shaxsiy foydalanuvchilar uchun ishlaydi
        if getattr(entity, 'premium', None) is not None or hasattr(entity, 'first_name'):
            user_id = entity.id
            text = (event.text or '').strip()
            
            # .off va .on buyruqlarini tekshirish
            if text == ".off":
                set_user_state(user_id, "MANUAL", entity.username, entity.first_name, entity.last_name)
                logger.info(f"Admin buyrug'i: {user_id} ({entity.first_name}) uchun AI o'chirildi.")
                await event.delete()  # Buyruqni o'chiramiz (mijoz ko'rmaydi)
                await client.send_message("me", f"❌ **{entity.first_name}** ({user_id}) uchun AI o'chirildi.")
                return
            elif text == ".on":
                set_user_state(user_id, "NOTIFIED", entity.username, entity.first_name, entity.last_name)
                logger.info(f"Admin buyrug'i: {user_id} ({entity.first_name}) uchun AI yoqildi.")
                await event.delete()  # Buyruqni o'chiramiz (mijoz ko'rmaydi)
                await client.send_message("me", f"✅ **{entity.first_name}** ({user_id}) uchun AI yoqildi.")
                return
            
            # Agar oddiy xabar yozsak, admin faolligini qayd etamiz va AI ni o'chiramiz
            import time
            last_admin_replies[user_id] = time.time()
            
            state = get_user_state(user_id)
            if state != "MANUAL":
                username = getattr(entity, 'username', '')
                first_name = getattr(entity, 'first_name', '')
                last_name = getattr(entity, 'last_name', '')
                
                set_user_state(user_id, "MANUAL", username, first_name, last_name)
                logger.info(f"Admin qo'lda javob berdi. Foydalanuvchi {user_id} MANUAL holatiga o'tkazildi (AI o'chirildi).")
    except Exception as e:
        logger.error(f"Chiquvchi xabarni tekshirishda xatolik: {e}")
    finally:
        # Xabar yuborganimizdan keyin darhol offline bo'lamiz
        await set_offline()


async def main():
    # Ma'lumotlar bazasini ishga tushiramiz
    init_db()
    logger.info("Ma'lumotlar bazasi muvaffaqiyatli ishga tushdi.")
    
    # Client ulanishi
    logger.info(f"Foydalanuvchi profiliga ulanmoqda: {PHONE_NUMBER}")
    await client.start(phone=PHONE_NUMBER)
    
    # Dastlabki holatni offline qilish
    await set_offline()
    
    # Offline saqlovchi fon vazifasini ishga tushiramiz
    client.loop.create_task(offline_daemon())
    logger.info("Fon rejimidagi offline daemon ishga tushirildi.")
    
    logger.info("Userbot muvaffaqiyatli ishga tushdi va xabarlarni eshitmoqda...")
    
    # Botni ishchi holatda ushlab turish
    await client.run_until_disconnected()

if __name__ == '__main__':
    try:
        client.loop.run_until_complete(main())
    except KeyboardInterrupt:
        logger.info("Bot to'xtatildi.")
