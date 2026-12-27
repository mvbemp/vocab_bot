"""Botning barcha matnlari (o'zbek tili, lotin yozuvi)."""

WELCOME = (
    "Assalomu alaykum! 👋\n\n"
    "Men ingliz tili so'zlarini <b>intervalli takrorlash</b> usulida yodlashga yordam beraman. "
    "Har bir so'z 1, 2, 7 va 30 kundan keyin takrorlanadi, shunda u uzoq xotirada qoladi.\n\n"
    "Keling, avval sozlab olamiz."
)
WELCOME_BACK = "Qaytganingizdan xursandman! 😊\nBugungi mashg'ulot uchun /today ni bosing.\nBarcha buyruqlar: /help"

ASK_LEVEL = "1️⃣ Ingliz tili darajangizni tanlang:"
ASK_COUNT = "2️⃣ Kuniga nechta yangi so'z o'rganmoqchisiz?"
ASK_TIME = "3️⃣ Har kuni soat nechada eslatma yuboray?"
ASK_TIME_CUSTOM = "Vaqtni <b>SS:DD</b> ko'rinishida yozing, masalan: <code>07:30</code>"
BAD_TIME = "Vaqt noto'g'ri. <b>SS:DD</b> ko'rinishida yozing, masalan: <code>21:15</code>"

ONBOARD_DONE = (
    "✅ Tayyor!\n\n"
    "Daraja: <b>{level}</b>\n"
    "Kunlik yangi so'zlar: <b>{count}</b> ta\n"
    "Eslatma vaqti: <b>{time}</b>\n\n"
    "Hoziroq boshlaymizmi?"
)
NEED_START = "Avval /start buyrug'i orqali botni sozlab oling."

SETTINGS = (
    "⚙️ <b>Sozlamalar</b>\n\n"
    "Daraja: <b>{level}</b>\n"
    "Kunlik yangi so'zlar: <b>{count}</b> ta\n"
    "Eslatma vaqti: <b>{time}</b>\n\n"
    "Nimani o'zgartiramiz?"
)
SAVED = "✅ Saqlandi."

BTN_LEVEL = "📚 Daraja"
BTN_COUNT = "🔢 So'zlar soni"
BTN_TIME = "⏰ Eslatma vaqti"
BTN_START = "▶️ Boshlash"
BTN_SHOW = "👁 Javobni ko'rsatish"
BTN_KNOW = "✅ Bildim"
BTN_DONT = "❌ Bilmadim"
BTN_LEARNED = "✅ Yodladim, keyingisi"
BTN_CUSTOM_TIME = "⌨️ Boshqa vaqt"
BTN_EXTRA = "➕ Yana 5 ta so'z"
BTN_SKIP = "⏭ O'tkazib yuborish"
BTN_LEVEL_UP = "➡️ {level} darajasiga o'tish"

CARD_NEW = (
    "🆕 <b>Yangi so'z</b> ({i}/{n})\n\n"
    "🇬🇧 <b>{word}</b> {transcription}\n"
    "🇺🇿 {translation}"
)
CARD_REV_EN = "🔁 <b>Takrorlash</b> ({i}/{n})\n\n🇬🇧 <b>{word}</b>\n\n<i>O'zbekcha tarjimasini eslang...</i>"
CARD_REV_UZ = "🔁 <b>Takrorlash</b> ({i}/{n})\n\n🇺🇿 <b>{translation}</b>\n\n<i>Inglizchasini eslang...</i>"
CARD_ANSWER = "🇬🇧 <b>{word}</b> {transcription}\n🇺🇿 <b>{translation}</b>"
CARD_EXAMPLE = "\n\n📝 {example_en}\n<i>{example_uz}</i>"
CARD_REV_REVEALED = "🔁 <b>Takrorlash</b> ({i}/{n})\n\n{answer}"

ALREADY_COUNTED = "Bu javob allaqachon hisoblangan."
SESSION_GONE = "Bu mashg'ulot eskirgan. Yangisini boshlang: /today"
ANS_KNOW = "Zo'r! 👍"
ANS_DONT = "Hechqisi yo'q, ertaga yana so'rayman."
ANS_LEARNED = "Ertaga takrorlaymiz!"

SUMMARY = "🏁 <b>Mashg'ulot tugadi!</b>\n"
SUMMARY_NEW = "\n🆕 Yangi so'zlar: <b>{n}</b> ta"
SUMMARY_REV = "\n✅ To'g'ri: <b>{c}</b>\n❌ Xato: <b>{w}</b>"
SUMMARY_DAY_DONE = "\n\n🎉 Bugungi reja bajarildi! Ketma-ket kunlar: <b>{streak}</b> 🔥"
SUMMARY_LEFT = "\n\nBugun yana: {due} ta takrorlash, {new} ta yangi so'z. /today"

TODAY_DONE = "✅ Bugungi mashg'ulot bajarildi! Ertaga yana ko'rishamiz.\nQo'shimcha so'z kerak bo'lsa: /new"
NO_REVIEW = "Hozircha takrorlanadigan so'z yo'q. 👌"
NEXT_REVIEW = "\nKeyingi takrorlash: <b>{date}</b>"
NEW_DONE_TODAY = "Bugungi {n} ta yangi so'z olindi. 👏\nYana o'rganmoqchimisiz?"
LEVEL_EXHAUSTED = "🎓 <b>{level}</b> darajasidagi barcha so'zlarni ko'rib chiqdingiz!\nKeyingi darajaga o'tamizmi?"
ALL_LEVELS_DONE = (
    "🏆 Barcha darajalardagi so'zlarni ko'rib chiqdingiz! Ajoyib natija.\n"
    "/add orqali o'zingiz uchrangan so'zlarni qo'shib boring."
)
LEVEL_CHANGED = "✅ Daraja <b>{level}</b> ga o'zgartirildi. Yangi so'zlar: /new"

REMIND_MORNING = "☀️ Xayrli kun!\nBugun <b>{due}</b> ta takrorlash va <b>{new}</b> ta yangi so'z bor."
REMIND_EVENING = (
    "🌙 Bugungi mashg'ulot hali tugallanmagan.\n"
    "Qoldi: <b>{due}</b> ta takrorlash va <b>{new}</b> ta yangi so'z. 10 daqiqa ajratamizmi?"
)

ADD_ASK_WORD = "➕ Qo'shmoqchi bo'lgan inglizcha so'zni yozing:\n(bekor qilish: /cancel)"
ADD_BAD_WORD = "So'z faqat lotin harflari, bo'sh joy, chiziqcha va apostrofdan iborat bo'lsin (50 belgigacha)."
ADD_ASK_TRANSLATION = "<b>{word}</b> so'zining o'zbekcha tarjimasini yozing:"
ADD_BAD_TRANSLATION = "Tarjima 1–100 belgi bo'lsin."
ADD_ASK_EXAMPLE = "Misol gap yozing (ixtiyoriy):"
ADD_DONE = "✅ <b>{word}</b> — {translation} qo'shildi. Ertaga birinchi takrorlash bo'ladi."
ADD_EXISTS_OWN = "Siz <b>{word}</b> so'zini avval qo'shgansiz."
ADD_EXISTS_LEARNING = "<b>{word}</b> so'zi allaqachon o'rganilmoqda."
ADD_FROM_DICT = (
    "<b>{word}</b> lug'atda bor ekan: {translation}\n"
    "✅ O'rganishga qo'shildi, ertaga takrorlaymiz."
)
CANCELLED = "Bekor qilindi."

STATS = (
    "📊 <b>Statistika</b>\n\n"
    "🎓 Yodlangan: <b>{mastered}</b>\n"
    "📖 Jarayonda: <b>{learning}</b>\n"
    "🔁 Bugun takrorlash: <b>{due}</b>\n"
    "🔥 Ketma-ket kunlar: <b>{streak}</b>\n\n"
    "Daraja: <b>{level}</b> (ko'rilmagan so'zlar: {unseen})"
)

HELP = (
    "ℹ️ <b>Yordam</b>\n\n"
    "/today — bugungi mashg'ulot (takrorlash + yangi so'zlar)\n"
    "/new — yangi so'zlar\n"
    "/review — takrorlash\n"
    "/add — o'z so'zingizni qo'shish\n"
    "/stats — statistika\n"
    "/settings — daraja, so'zlar soni, eslatma vaqti\n"
    "/help — yordam\n\n"
    "<b>Qanday ishlaydi?</b>\n"
    "Yangi so'z o'rganilgach, u 1, 2, 7 va 30 kundan keyin takrorlanadi. "
    "\"Bildim\" desangiz so'z keyingi bosqichga o'tadi, \"Bilmadim\" desangiz boshidan "
    "boshlanadi va ertaga yana so'raladi. 30 kunlik takrorlashdan o'tgan so'z yodlangan hisoblanadi.\n\n"
    "Takrorlashni o'tkazib yuborsangiz, so'zlar yo'qolmaydi: keyingi safar birinchi chiqadi."
)

COMMANDS = [
    ("today", "Bugungi mashg'ulot"),
    ("new", "Yangi so'zlar"),
    ("review", "Takrorlash"),
    ("add", "So'z qo'shish"),
    ("stats", "Statistika"),
    ("settings", "Sozlamalar"),
    ("help", "Yordam"),
]
