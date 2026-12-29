// Botning barcha matnlari (o'zbek tili, lotin yozuvi). app/texts.py dan avtomatik olingan.
export const T = {
 "ADD_ASK_EXAMPLE": "Misol gap yozing (ixtiyoriy):",
 "ADD_ASK_TRANSLATION": "<b>{word}</b> so'zining o'zbekcha tarjimasini yozing:",
 "ADD_ASK_WORD": "➕ Qo'shmoqchi bo'lgan inglizcha so'zni yozing:\n(bekor qilish: /cancel)",
 "ADD_BAD_TRANSLATION": "Tarjima 1–100 belgi bo'lsin.",
 "ADD_BAD_WORD": "So'z faqat lotin harflari, bo'sh joy, chiziqcha va apostrofdan iborat bo'lsin (50 belgigacha).",
 "ADD_DONE": "✅ <b>{word}</b> — {translation} qo'shildi. Ertaga birinchi takrorlash bo'ladi.",
 "ADD_EXISTS_LEARNING": "<b>{word}</b> so'zi allaqachon o'rganilmoqda.",
 "ADD_EXISTS_OWN": "Siz <b>{word}</b> so'zini avval qo'shgansiz.",
 "ADD_FROM_DICT": "<b>{word}</b> lug'atda bor ekan: {translation}\n✅ O'rganishga qo'shildi, ertaga takrorlaymiz.",
 "ALL_LEVELS_DONE": "🏆 Barcha darajalardagi so'zlarni ko'rib chiqdingiz! Ajoyib natija.\n/add orqali o'zingiz uchrangan so'zlarni qo'shib boring.",
 "ALREADY_COUNTED": "Bu javob allaqachon hisoblangan.",
 "ANS_DONT": "Hechqisi yo'q, ertaga yana so'rayman.",
 "ANS_KNOW": "Zo'r! 👍",
 "ANS_LEARNED": "Ertaga takrorlaymiz!",
 "ASK_COUNT": "2️⃣ Kuniga nechta yangi so'z o'rganmoqchisiz?",
 "ASK_LEVEL": "1️⃣ Ingliz tili darajangizni tanlang:",
 "ASK_TIME": "3️⃣ Har kuni soat nechada eslatma yuboray?",
 "ASK_TIME_CUSTOM": "Vaqtni <b>SS:DD</b> ko'rinishida yozing, masalan: <code>07:30</code>",
 "BAD_TIME": "Vaqt noto'g'ri. <b>SS:DD</b> ko'rinishida yozing, masalan: <code>21:15</code>",
 "BTN_CONTINUE": "▶️ Davom etish",
 "BTN_COUNT": "🔢 So'zlar soni",
 "BTN_CUSTOM_TIME": "⌨️ Boshqa vaqt",
 "BTN_DONT": "❌ Bilmadim",
 "BTN_EXTRA": "➕ Yana 5 ta so'z",
 "BTN_KNOW": "✅ Bildim",
 "BTN_LEARNED": "✅ Yodladim, keyingisi",
 "BTN_LEVEL": "📚 Daraja",
 "BTN_LEVEL_UP": "➡️ {level} darajasiga o'tish",
 "BTN_SHOW": "👁 Javobni ko'rsatish",
 "BTN_SKIP": "⏭ O'tkazib yuborish",
 "BTN_START": "▶️ Boshlash",
 "BTN_TIME": "⏰ Eslatma vaqti",
 "CANCELLED": "Bekor qilindi.",
 "CARD_ANSWER": "🇬🇧 <b>{word}</b> {transcription}\n🇺🇿 <b>{translation}</b>",
 "CARD_EXAMPLE": "\n\n📝 {example_en}\n<i>{example_uz}</i>",
 "CARD_NEW": "🆕 <b>Yangi so'z</b> ({i}/{n})\n\n🇬🇧 <b>{word}</b> {transcription}\n🇺🇿 {translation}",
 "CARD_REV_EN": "🔁 <b>Takrorlash</b> ({i}/{n})\n\n🇬🇧 <b>{word}</b>\n\n<i>O'zbekcha tarjimasini eslang...</i>",
 "CARD_REV_REVEALED": "🔁 <b>Takrorlash</b> ({i}/{n})\n\n{answer}",
 "CARD_REV_UZ": "🔁 <b>Takrorlash</b> ({i}/{n})\n\n🇺🇿 <b>{translation}</b>\n\n<i>Inglizchasini eslang...</i>",
 "COMMANDS": [
  [
   "today",
   "Bugungi mashg'ulot"
  ],
  [
   "new",
   "Yangi so'zlar"
  ],
  [
   "review",
   "Takrorlash"
  ],
  [
   "add",
   "So'z qo'shish"
  ],
  [
   "stats",
   "Statistika"
  ],
  [
   "settings",
   "Sozlamalar"
  ],
  [
   "help",
   "Yordam"
  ]
 ],
 "HELP": "❓ <b>Qanday ishlaydi?</b>\n\n1️⃣ Har kuni <b>▶️ Boshlash</b> tugmasini bosing.\n2️⃣ Yangi so'zni o'qing va <b>✅ Yodladim</b> ni bosing.\n3️⃣ Takrorlashda so'zni eslashga harakat qiling, keyin <b>👁 Javobni ko'rsatish</b> ni bosing.\n4️⃣ Esladingizmi — <b>✅ Bildim</b>, eslay olmadingizmi — <b>❌ Bilmadim</b>.\n\nHar bir so'zni men 1, 2, 7 va 30 kundan keyin o'zim qayta so'rayman. Takrorlash vaqti kelganda eslatma yuboraman 🔔, siz faqat tugmani bosasiz.\n\n\"Bilmadim\" desangiz — qo'rqmang, so'z ertaga yana chiqadi. 30 kunlik takrorlashdan o'tgan so'z <b>yodlangan</b> hisoblanadi 🎓\n\n<b>Buyruqlar</b> (tugmalar o'rniga ham ishlatsa bo'ladi):\n/today — bugungi mashg'ulot\n/new — yangi so'zlar\n/review — faqat takrorlash\n/add — o'z so'zingizni qo'shish\n/stats — natijalar\n/settings — daraja, so'zlar soni, eslatma vaqti",
 "LEVEL_CHANGED": "✅ Daraja <b>{level}</b> ga o'zgartirildi. Davom etish uchun <b>▶️ Boshlash</b> ni bosing.",
 "LEVEL_EXHAUSTED": "🎓 <b>{level}</b> darajasidagi barcha so'zlarni ko'rib chiqdingiz!\nKeyingi darajaga o'tamizmi?",
 "MENU_ADD": "➕ So'z qo'shish",
 "MENU_BUTTONS": [
  "▶️ Boshlash",
  "⚙️ Sozlamalar",
  "❓ Yordam",
  "➕ So'z qo'shish",
  "📊 Natijalarim"
 ],
 "MENU_HELP": "❓ Yordam",
 "MENU_HINT": "👇 Pastdagi tugmalardan foydalaning.\nHar kuni faqat <b>▶️ Boshlash</b> tugmasini bossangiz kifoya — qolganini o'zim hisoblab boraman.",
 "MENU_SETTINGS": "⚙️ Sozlamalar",
 "MENU_START": "▶️ Boshlash",
 "MENU_STATS": "📊 Natijalarim",
 "NEED_START": "Avval /start buyrug'i orqali botni sozlab oling.",
 "NEW_DONE_TODAY": "Bugungi {n} ta yangi so'z olindi. 👏\nYana o'rganmoqchimisiz?",
 "NEXT_REVIEW": "\nKeyingi takrorlash: <b>{date}</b>",
 "NO_REVIEW": "Hozircha takrorlanadigan so'z yo'q. 👌",
 "ONBOARD_DONE": "✅ Tayyor!\n\nDaraja: <b>{level}</b>\nKunlik yangi so'zlar: <b>{count}</b> ta\nEslatma vaqti: <b>{time}</b>\n\nHoziroq boshlaymizmi?",
 "PROGRESS": "\n\n📈 <b>Rivojlanishingiz</b>\n{level}: <code>{bar}</code> {pct}% ({seen}/{total})\nShu hafta: <b>{w_learned}</b> yangi so'z, <b>{w_reviewed}</b> takrorlash{trend}\nEng uzun seriya: <b>{best}</b> kun · Faol kunlar: <b>{active}</b>",
 "PROGRESS_ACC": "\nTo'g'ri javoblar: <b>{acc}%</b>",
 "PROGRESS_NEXT": "\n\n🎯 Keyingi yutuq: {emoji} {title} — {have}/{goal}",
 "REMIND_EVENING": "🌙 <b>Bugungi takrorlash hali qilinmadi.</b>\nQoldi: <b>{due}</b> ta takrorlash va <b>{new}</b> ta yangi so'z.\nSo'zlar esdan chiqmasligi uchun bugun takrorlab olaylik!",
 "REMIND_MORNING": "🔔 <b>Takrorlash vaqti keldi!</b>\nBugun <b>{due}</b> ta takrorlash va <b>{new}</b> ta yangi so'z bor.\nBor-yo'g'i 5–10 daqiqa ketadi.",
 "REMIND_STREAK": "\n🔥 Ketma-ket <b>{streak}</b> kun — seriyani uzmang!",
 "REMIND_WEEKLY": "\n\n📈 <b>O'tgan hafta:</b> {learned} ta yangi so'z, {reviewed} ta takrorlash, {days} kun faol bo'ldingiz.",
 "SAVED": "✅ Saqlandi.",
 "SESSION_GONE": "Bu mashg'ulot eskirgan. Yangisini boshlang: /today",
 "SETTINGS": "⚙️ <b>Sozlamalar</b>\n\nDaraja: <b>{level}</b>\nKunlik yangi so'zlar: <b>{count}</b> ta\nEslatma vaqti: <b>{time}</b>\n\nNimani o'zgartiramiz?",
 "STATS": "📊 <b>Statistika</b>\n\n🎓 Yodlangan: <b>{mastered}</b>\n📖 Jarayonda: <b>{learning}</b>\n🔁 Bugun takrorlash: <b>{due}</b>\n🔥 Ketma-ket kunlar: <b>{streak}</b>\n\nDaraja: <b>{level}</b> (ko'rilmagan so'zlar: {unseen})",
 "SUMMARY": "🏁 <b>Mashg'ulot tugadi!</b>\n",
 "SUMMARY_DAY_DONE": "\n\n🎉 Bugungi reja bajarildi! Ketma-ket kunlar: <b>{streak}</b> 🔥",
 "SUMMARY_LEFT": "\n\nBugun yana: {due} ta takrorlash, {new} ta yangi so'z qoldi.",
 "SUMMARY_NEW": "\n🆕 Yangi so'zlar: <b>{n}</b> ta",
 "SUMMARY_REV": "\n✅ To'g'ri: <b>{c}</b>\n❌ Xato: <b>{w}</b>",
 "TODAY_DONE": "✅ Bugungi mashg'ulot bajarildi! Ertaga takrorlash vaqti kelganda o'zim eslataman. 🔔",
 "TREND_DOWN": " ⬇️",
 "TREND_UP": " ⬆️",
 "WEBAPP_BUTTON": "📱 Ilova",
 "WEBAPP_HINT": "📱 Kartochkalarni qulay ilovada ham o'rganishingiz mumkin — natijalar bot bilan bir xil.",
 "WELCOME": "Assalomu alaykum! 👋\n\nMen ingliz tili so'zlarini <b>intervalli takrorlash</b> usulida yodlashga yordam beraman. Har bir so'z 1, 2, 7 va 30 kundan keyin takrorlanadi, shunda u uzoq xotirada qoladi.\n\nKeling, avval sozlab olamiz.",
 "WELCOME_BACK": "Qaytganingizdan xursandman! 😊\nBugungi mashg'ulot uchun <b>▶️ Boshlash</b> tugmasini bosing."
};

export function fmt(s, v) {
  return s.replace(/\{(\w+)\}/g, (m, k) => (k in v ? String(v[k]) : m));
}
