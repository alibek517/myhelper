# Telegram Avtomatik Javob Beruvchi Userbot 🤖

Ushbu loyiha maxsus Telegram userbot hisoblanadi. U sizga ilk bor yozgan (oldin suhbatlashilmagan) mijozlarga avtomatik tarzda salomlashish va oflayn xabarini yuboradi, hamda bu haqda sizni (adminni) ogohlantiradi.

---

## 🛠 Ishlash prinsipi

1. **Yangi mijoz (ilk bor yozgan) yozganda (2 bosqichli javob):**
   - **1-xabar:** Bot uning yozganini aniqlab, darhol javob beradi:
     > 🤖 Assalomu alaykum! Sizga qanday yordam bera olaman?
   - **2-xabar (mijoz birinchi xabarga javob yozgach):** Bot ikkinchi xabarni yuboradi:
     > 🔔 Hurmatli mijoz! Adminimiz hozirda oflayn holatda. Iltimos, biroz kuting. 5–10 daqiqa ichida sizga javob beramiz.
   - Bot sizning **Saved Messages (Saqlangan xabarlar)** chatingizga mijoz haqidagi ma'lumotlarni yuboradi.

2. **Siz yozishib yurgan (tanish) odamingiz yozganda (kunda 1 marta javob):**
   - Agar do'stingiz yoki tanish mijozingiz yozsa, bot ularga "qanday yordam bera olaman" deb so'ramaydi.
   - Buning o'rniga, har yangi kunda birinchi marta xabar yozganlarida bot ularga darhol quyidagi xabarni yuboradi:
     > 🤖 Assalomu alaykum! Adminimiz hozirda oflayn holatda. Iltimos, biroz kuting. 5–10 daqiqa ichida sizga javob beradi.
   - Ushbu xabar yangi kunda faqat birinchi marta yuboriladi. Kun davomidagi keyingi xabarlarga bot qayta javob yozib xalaqit bermaydi.

3. **Admin o'zi javob yozganda:**
   - Agar yangi mijozga chatda o'zingiz qo'lda javob yozsangiz, bot uni avtomatik ravishda `MANUAL` (tanishlar) holatiga o'tkazadi va yangi mijozlar uchun mo'ljallangan avtomatik javoblar zanjiri to'xtatiladi.



---

## 🚀 O'rnatish va Ishga tushirish

### 1-qadam: API ma'lumotlarini olish
Userbot Telegram hisobingiz nomidan ishlashi uchun maxsus API kalitlar kerak:
1. Brauzerda [my.telegram.org](https://my.telegram.org) saytiga kiring.
2. Telefon raqamingizni kiriting (`+998 93 707 80 47`) va Telegram'ga kelgan kod orqali tizimga kiring.
3. **API development tools** bo'limiga kiring.
4. Yangi ilova yarating (masalan, App Title: `HelperBot`, Short Name: `helperbot`).
5. Sahifada paydo bo'lgan **App api_id** va **App api_hash** qiymatlarini nusxalab oling.

### 2-qadam: Sozlamalarni sozlash
Loyiha papkasidagi `.env` faylini matn muharriri (Notepad, VS Code va hk) orqali oching va quyidagi qatorlarni to'ldiring:
```env
API_ID=sizning_api_id
API_HASH=sizning_api_hash
PHONE_NUMBER=+998937078047
ADMIN_CHAT_ID=me
```
*Izoh: `ADMIN_CHAT_ID=me` ko'rinishida qolsa, xabarnomalar o'zingizning Saqlangan xabarlar chatingizga keladi.*

### 3-qadam: Kerakli kutubxonalarni o'rnatish
Buyruqlar satrini (Terminal/CMD) oching va quyidagi buyruqni ishga tushiring:
```bash
pip install -r requirements.txt
```

### 4-qadam: Botni ishga tushirish
Quyidagi buyruq yordamida botni ishga tushiring:
```bash
python main.py
```

*Birinchi marta ishga tushganda, terminal sizdan:*
1. Telefon raqamingizni so'raydi (agar `.env` da yozilgan bo'lsa, avtomatik oladi).
2. Telegram ilovangizga keladigan **bir martalik tasdiqlash kodi (OTP)** ni so'raydi (uni kiriting).
3. Agar hisobingizda ikki bosqichli himoya (2FA password) o'rnatilgan bo'lsa, **parolingizni** so'raydi (uni kiriting).

Tizimga muvaffaqiyatli kirilgandan so'ng `userbot_session.session` nomli fayl yaratiladi. Keyingi safar ishga tushganda kod so'ralmaydi.

---

## 🗄 Ma'lumotlar bazasi
Barcha mijozlar holati `userbot.db` nomli SQLite ma'lumotlar bazasi faylida saqlanadi. Agar botni qayta ishga tushirsangiz ham foydalanuvchilar holati yo'qolmaydi.
