# So'z yodlash boti 🇬🇧→🇺🇿

Ingliz tili so'zlarini **intervalli takrorlash** usulida yodlatadigan Telegram bot.
So'z o'rganilgan kundan **1, 2, 7 va 30 kun** o'tib takrorlanadi.

- Darajalar: A1, A2, B1, B2, C1 — jami **2996 ta so'z** (A1 486, A2 540, B1 614, B2 676, C1 680),
  har birida transkripsiya, o'zbekcha tarjima va misol gap
- Oddiy foydalanish: pastdagi tugmalar (▶️ Boshlash, 📊 Natijalarim, ➕ So'z qo'shish, ⚙️ Sozlamalar, ❓ Yordam) — buyruqlarni yodlash shart emas
- Takrorlash vaqti kelganda har kuni o'zi eslatadi (tanlangan vaqtda), mashg'ulot bajarilmagan bo'lsa 20:00 da yana eslatadi
- `/add` orqali o'z so'zlaringizni qo'shish
- Statistika: yodlangan so'zlar, jarayondagi so'zlar, ketma-ket kunlar
- **📈 Shaxsiy rivojlanish**: daraja bo'yicha o'sish, 30 kunlik faollik grafigi, xotira bosqichlari,
  shu hafta va o'tgan hafta taqqoslanishi, eng uzun seriya, yutuqlar (🌱 birinchi so'z … 🏆 30 kun ketma-ket).
  Dushanba kungi eslatmaga o'tgan haftaning qisqa hisoboti qo'shiladi
- **📱 Mini App** — kartochkalarni Telegram ichida ochiladigan chiroyli ilovada o'rganish
  Bot bilan bir xil baza: qayerda o'rgansangiz ham natija bitta
- **🔊 Tabiiy talaffuz**: so'z (oddiy va sekin) hamda misol gap neyron ovoz bilan o'qiladi

Texnologiyalar: Python 3.11+, aiogram 3, SQLite, APScheduler.

---

## 1. BotFather'dan token olish

1. Telegram'da **@BotFather** ni oching va `/start` bosing.
2. `/newbot` buyrug'ini yuboring.
3. Bot uchun nom yozing (masalan: `So'z yodlash`).
4. Bot uchun username yozing. U `bot` bilan tugashi kerak (masalan: `soz_yodlash_bot`).
5. BotFather sizga quyidagiga o'xshash token beradi:
   `1234567890:AAH...`
   **Bu tokenni hech kimga bermang.** Token kimning qo'lida bo'lsa, bot o'shaning ixtiyorida bo'ladi.
6. Agar token tasodifan oshkor bo'lsa: @BotFather → `/revoke` → yangi token oling.

## 2. O'rnatish (kompyuterda)

Python 3.11 yoki undan yangi versiya kerak: `python3 --version`.

```bash
cd vocab_bot
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
```

`.env` faylini oching va tokenni yozing:

```
BOT_TOKEN=1234567890:AAH...
```

`.env` fayli `.gitignore` da turibdi, shuning uchun git'ga tushmaydi.

## 3. Ishga tushirish

```bash
python -m app.main
```

Telegram'da botingizni topib `/start` bosing. To'xtatish uchun terminalda `Ctrl+C` bosing.

Testlarni ishga tushirish:

```bash
pytest -q
```

## 4. Serverga joylash

Server sifatida Ubuntu 22.04/24.04 VPS misol qilib olingan. Quyidagi ikki usuldan birini tanlang.

### Bepul va kartasiz: Render + bazani Telegram kanalida saqlash ⭐

Render'ning bepul rejasida disk vaqtinchalik, shuning uchun baza **yopiq Telegram kanalida**
saqlanadi: bot har daqiqada (o'zgarish bo'lsa) mahkamlangan xabardagi faylni yangilaydi,
qayta ishga tushganda o'sha yerdan tiklaydi, kuniga bir nusxani tarix uchun qoldiradi.

1. Telegram'da **yopiq kanal** yarating va botni unga **admin** qiling — bot kanalga
   `BACKUP_CHAT_ID=-100...` deb yozadi.
2. https://render.com ga GitHub orqali kiring → **New → Blueprint** → shu repo.
   So'ralganda `BOT_TOKEN` va `BACKUP_CHAT_ID` ni kiriting. Qolgani (`render.yaml`) avtomatik.
3. Tayyor: bot webhook rejimida ishlaydi, Telegram xabari kelsa uxlab qolgan servisni uyg'otadi,
   bot har 10 daqiqada o'zini ham uyg'otib turadi. Zaxira sifatida GitHub Actions
   (`.github/workflows/keepalive.yml`) — repo *Settings → Variables* ga `KEEPALIVE_URL` qo'shing.

Bot bir vaqtda faqat bitta joyda ishlashi kerak: Render'da ishga tushgach, lokal nusxa
webhook'ni ko'rib, bazaga tegmasdan o'zi to'xtaydi.

### Bepul: shu kompyuterning o'zida doimiy ishlatish (macOS)

```bash
brew install cloudflared
scripts/install_service.sh          # o'chirish: scripts/install_service.sh remove
```

Bot macOS xizmati bo'lib ishlaydi: kompyuter yoqilganda o'zi ishga tushadi, to'xtab qolsa
20 soniyada qayta yonadi, ishlayotganda kompyuter uyquga ketmaydi. Mini App uchun bepul
Cloudflare tunnel ochiladi; uning manzili har qayta ishga tushganda o'zgaradi, lekin bot
yangi manzilni "📱 Ilova" tugmasiga o'zi ulaydi. Kompyuter o'chsa yoki internet uzilsa, bot ham
to'xtaydi — butunlay mustaqil ishlashi uchun quyidagi server usulini tanlang.

### Bepul server: Oracle Cloud "Always Free" + bitta buyruq

1. https://www.oracle.com/cloud/free/ da akkaunt oching (karta faqat tasdiqlash uchun, pul yechilmaydi).
2. *Compute → Instances → Create instance*: obraz **Ubuntu 24.04**, shakl **VM.Standard.A1.Flex**
   (yoki E2.1.Micro), *Add SSH keys* bo'limiga `~/.ssh/vocab_bot_deploy.pub` mazmunini qo'ying.
3. *Networking → Virtual cloud network → Security List → Add Ingress Rules*: manba `0.0.0.0/0`,
   TCP portlar `80,443`.
4. Kompyuterda (bot lokal ishlayotgan bo'lsa, avval to'xtating):
   ```bash
   COPY_DB=1 scripts/deploy.sh <server-ip>
   ```
   Skript Docker'ni o'rnatadi, fayllar va bazani ko'chiradi, HTTPS (Caddy + bepul `<ip>.sslip.io`)
   bilan ishga tushiradi. Yangilash uchun keyin shunchaki `scripts/deploy.sh <server-ip>`.

### A usul: Docker (eng oson)

```bash
# serverda
sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
git clone <repo-manzili> vocab_bot   # yoki fayllarni scp orqali ko'chiring
cd vocab_bot
cp .env.example .env && nano .env    # BOT_TOKEN ni yozing
sudo docker compose up -d --build
```

Foydali buyruqlar:

```bash
sudo docker compose logs -f          # loglar
sudo docker compose restart          # qayta ishga tushirish
sudo docker compose up -d --build    # kod yangilangandan keyin
```

Baza `storage/bot.db` faylida saqlanadi. U konteynerdan tashqarida turadi, shuning uchun
qayta qurishda ma'lumotlar yo'qolmaydi.

### B usul: systemd

```bash
sudo apt update && sudo apt install -y python3 python3-venv git
sudo useradd -r -m -d /opt/vocab_bot vocabbot
sudo -u vocabbot git clone <repo-manzili> /opt/vocab_bot   # yoki fayllarni ko'chiring
cd /opt/vocab_bot
sudo -u vocabbot python3 -m venv .venv
sudo -u vocabbot .venv/bin/pip install -r requirements.txt
sudo -u vocabbot cp .env.example .env
sudo -u vocabbot nano .env           # BOT_TOKEN ni yozing
sudo chmod 600 .env

sudo cp deploy/vocab-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now vocab-bot
```

Foydali buyruqlar:

```bash
sudo systemctl status vocab-bot
sudo journalctl -u vocab-bot -f      # loglar
sudo systemctl restart vocab-bot
```

### Zaxira nusxa

Hamma ma'lumot bitta faylda: `storage/bot.db`. Uni vaqti-vaqti bilan nusxalab qo'ying:

```bash
sqlite3 storage/bot.db ".backup 'backup-$(date +%F).db'"
```

> Bitta token bilan botni faqat **bitta joyda** ishga tushiring. Kompyuterda va serverda bir vaqtda
> ishlatsangiz, Telegram `Conflict` xatosini beradi.

---

## Sozlamalar (`.env`)

| O'zgaruvchi    | Standart qiymat   | Izoh                        |
|----------------|-------------------|-----------------------------|
| `BOT_TOKEN`    | —                 | BotFather bergan token      |
| `DB_PATH`      | `storage/bot.db`  | SQLite fayli                |
| `DEFAULT_TZ`   | `Asia/Tashkent`   | Yangi foydalanuvchilarning vaqt mintaqasi |
| `EVENING_TIME` | `20:00`           | Kechki qo'shimcha eslatma   |
| `WEBAPP_URL`   | —                 | Mini App'ning HTTPS manzili (bo'sh bo'lsa ilova o'chiq) |
| `WEBAPP_HOST`  | `127.0.0.1`       | Mini App serveri tinglaydigan manzil (Docker'da `0.0.0.0`) |
| `WEBAPP_PORT`  | `8080`            | Mini App serveri porti      |
| `TTS_VOICE`    | `en-US-AvaNeural` | Talaffuz ovozi              |

## 📱 Mini App (Telegram ichidagi ilova)

Bot ishga tushganda `WEBAPP_PORT` portida kichik veb-server ham ochiladi (`webapp/index.html`
va `/api/...`). Telegram ilovani faqat **HTTPS** manzil orqali ochadi, shuning uchun:

1. Serveringizga domen ulang va HTTPS bilan `127.0.0.1:8080` ga yo'naltiring. Eng oddiysi — Caddy:
   ```
   bot.sizningdomen.uz {
       reverse_proxy 127.0.0.1:8080
   }
   ```
   Caddy HTTPS sertifikatini o'zi oladi.
2. `.env` ga `WEBAPP_URL=https://bot.sizningdomen.uz` yozing va botni qayta ishga tushiring.
3. Bot o'zi chat pastidagi **📱 Ilova** tugmasini o'rnatadi. `/start` va `/help` da ham ilova tugmasi chiqadi.

Domen bo'lmasa, sinab ko'rish uchun vaqtinchalik tunnel:

```bash
brew install cloudflared            # yoki https://github.com/cloudflare/cloudflared
cloudflared tunnel --url http://127.0.0.1:8080
```

U bergan `https://....trycloudflare.com` manzilini `WEBAPP_URL` ga yozing. Bu manzil har safar
o'zgaradi, shuning uchun doimiy ishlatishga domen kerak.

### Talaffuz

Ovoz [edge-tts](https://github.com/rany2/edge-tts) orqali (Microsoft neyron ovozi, `en-US-AvaNeural`)
yaratiladi va `storage/tts/` papkasida keshlanadi — har bir so'z bir marta yaratiladi.
Mashg'ulot boshlanganda kartalar ovozi fonda oldindan tayyorlanadi. Ovozni `.env` dagi
`TTS_VOICE` bilan almashtirish mumkin (masalan `en-GB-SoniaNeural`). Xizmat ishlamasa, ilova
telefonning o'z ovoziga o'tadi. Ovoz yaratish uchun so'z va misol gap matni Microsoft xizmatiga yuboriladi.

Xavfsizlik: har bir so'rov Telegram bergan `initData` imzosi bilan (bot tokeni orqali)
tekshiriladi, 24 soatdan eski imzo rad etiladi. Ilovani Telegram'dan tashqarida ochib
birovning ma'lumotini ko'rib bo'lmaydi.

## Buyruqlar

| Buyruq      | Vazifasi |
|-------------|----------|
| `/start`    | Birinchi sozlash: daraja, so'zlar soni, eslatma vaqti |
| `/today`    | Bugungi mashg'ulot: avval takrorlash, keyin yangi so'zlar |
| `/new`      | Yangi so'zlar |
| `/review`   | Takrorlash |
| `/add`      | O'z so'zingizni qo'shish (`/cancel` — bekor qilish) |
| `/stats`    | Statistika |
| `/settings` | Daraja, kunlik so'zlar soni, eslatma vaqti |
| `/help`     | Yordam |

## Takrorlash algoritmi (`app/srs.py`)

| Bosqich | Oxirgi takrorlashdan keyin | O'rganilgandan keyin (kechikmasa) |
|---------|---------------------------|-----------------------------------|
| 1       | 1 kun                     | 1-kun  |
| 2       | 1 kun                     | 2-kun  |
| 3       | 5 kun                     | 7-kun  |
| 4       | 23 kun                    | 30-kun |

- **Bildim** — so'z keyingi bosqichga o'tadi. Sana *haqiqiy* takrorlangan kundan hisoblanadi,
  shuning uchun kechikkan takrorlash jadvalni buzmaydi.
- **Bilmadim** — so'z 1-bosqichga qaytadi va ertaga yana so'raladi.
- 4-bosqichdan o'tgan so'z **yodlangan** hisoblanadi.
- O'tkazib yuborilgan takrorlashlar yo'qolmaydi va keyingi safar birinchi chiqadi.

## Fayllar tuzilmasi

```
app/
  main.py         ishga tushirish, dispatcher, scheduler
  config.py       .env ni o'qish
  db.py           SQLite: foydalanuvchilar, so'zlar, mashg'ulotlar
  srs.py          takrorlash algoritmi
  scheduler.py    eslatmalar (har daqiqada tekshiradi)
  safe_send.py    botni bloklagan foydalanuvchilarni ushlash
  texts.py        barcha matnlar
  keyboards.py    tugmalar
  webapp.py       Mini App serveri va API
  progress.py     shaxsiy rivojlanish statistikasi
  tts.py          talaffuz (neyron ovoz + kesh)
  handlers/       buyruqlar va tugmalar
data/words.json   so'zlar bazasi
webapp/           Mini App sahifasi (index.html)
tests/            pytest testlari
deploy/           systemd fayli
```

## Bot rasmi va tavsifi

`assets/avatar.svg` (manba) va `assets/avatar.png` — bot rasmi. Rasm va tavsifni bir buyruq bilan o'rnatish:

```bash
python scripts/set_profile.py
```

## So'z qo'shish yoki tuzatish

`data/words.json` faylini tahrirlang. Har bir yozuvda `word`, `transcription`,
`translation_uz`, `example_en`, `example_uz`, `level` maydonlari bo'lishi shart.

Ko'p so'zni birdaniga qo'shish uchun matnli fayl tayyorlang (har qatorda bitta so'z):

```
word|/wɜːd/|so'z|What does this word mean?|Bu so'z nimani anglatadi?
```

va skriptni ishga tushiring (bazada bor so'zlar o'tkazib yuboriladi):

```bash
python scripts/merge_wordlist.py B1 mening_sozlarim.txt
```
Bot qayta ishga tushganda o'zgarishlar bazaga avtomatik yoziladi. Takror so'z
qo'shib qo'ymaganingizni `pytest` bilan tekshiring.
