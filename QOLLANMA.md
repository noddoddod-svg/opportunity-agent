# Kunlik imkoniyatlar agenti: ishga tushirish qo'llanmasi

Agent har kuni 08:00 da (Toshkent) GitHub'ning bepul serverida ishlaydi: stajirovka, PhD,
konferensiya, yozgi maktab, stipendiya e'lonlarini topadi, sizning sohangizga mosini tanlaydi
va shartlari bilan Telegram, Gmail, Jarvis va desktop oynaga yetkazadi.

## 1. GitHub'ga joylash (5 daqiqa)
1. github.com'da yangi repo oching (masalan, `opportunity-agent`).
2. Shu zip ichidagi hamma narsani (ichki `.github` papkasi bilan) repoga yuklang.
3. Repo **public** bo'lsa Jarvis ma'lumotni qo'shimcha sozlamasiz o'qiy oladi. Maxfiy (private)
   qilsangiz, 4-bo'limdagi tokenni ham sozlash kerak.

## 2. Maxfiy kalitlar (Secrets)
Repo → Settings → Secrets and variables → Actions → New repository secret.
Kalitlarni hech qachon chatga yoki kod ichiga yozmang.

| Nomi | Nima | Qayerdan olinadi |
|---|---|---|
| TELEGRAM_BOT_TOKEN | Botingiz tokeni | @BotFather |
| TELEGRAM_CHAT_ID | Sizning chat raqamingiz | pastga qarang |
| GEMINI_API_KEY | Asosiy AI | aistudio.google.com → Get API key |
| GROQ_API_KEY | Zaxira AI (ixtiyoriy) | console.groq.com → API Keys |
| GMAIL_ADDRESS | Gmail manzilingiz | |
| GMAIL_APP_PASSWORD | Gmail "ilova paroli" | pastga qarang |

**Chat ID:** botingizga Telegram'da biror xabar yozing, keyin brauzerda
`https://api.telegram.org/bot<TOKEN>/getUpdates` ni oching va `"chat":{"id": ...}` dagi raqamni oling.

**Gmail ilova paroli:** Google akkaunt → Xavfsizlik → 2 bosqichli tasdiqlashni yoqing →
"Ilova parollari" (App passwords) → yangi parol yarating (16 belgi). Oddiy parolingiz ishlamaydi.

Telegram yoki Gmail'dan faqat bittasi sozlangan bo'lsa ham agent ishlaydi.

## 3. Birinchi sinov
Repo → Actions → "Kunlik imkoniyatlar" → Run workflow. 1-3 daqiqada Telegram'ga xabar kelishi kerak.
Xabar oxiridagi "Manbalar: ..." qatori nima ishlaganini ko'rsatadi (masalan, `RSS 4/6`, `AI: Gemini`).
Birinchi kuni ba'zi RSS manzillari ishlamasligi mumkin: agent ularni o'tkazib yuboradi, qolganlari
va veb-qidiruv ishlayveradi. Qaysi manba ishlamasligini Actions logidan ko'rasiz.

## 4. Jarvis
1. `jarvis_plugin/opportunities.py` (yoki alohida berilgan fayl) ni Jarvis'ning `plugins/` papkasiga tashlang.
2. Fayl boshidagi `LATEST_URL` da `<USERNAME>` va `<REPO>` ni o'zingiznikiga almashtiring.
3. Maxfiy repo bo'lsa: GitHub → Settings → Developer settings → Fine-grained token (faqat shu repo,
   Contents: Read-only) yarating va `OPPORTUNITIES_GITHUB_TOKEN` muhit o'zgaruvchisiga qo'ying.
4. Jarvis'ni qayta yoqing va ayting: "Bugun qanday imkoniyatlar bor?"

## 5. Desktop oyna
`python desktop_notify.py` bugungi ro'yxatni oynada ochadi (qo'shimcha o'rnatish shart emas).
Internetdan o'qishi uchun `LATEST_URL` muhit o'zgaruvchisini bering yoki `--url <havola>` yozing.
Windows'da har kirishda ochilishi uchun: Win+R → `shell:startup` → shu yerga
`python C:\yo'l\desktop_notify.py --url <havola>` ishga tushiradigan yorliq qo'ying.

## 6. Sozlash
Hammasi `opportunity_agent/config.py` da:
- `CORE`, `ADJACENT`, `ADJACENT_EXTRA`: yo'nalish so'zlari. **Asosiy sohangizni shu yerda tekshiring.**
- `FEEDS`: RSS manbalar (qo'shish/olib tashlash mumkin).
- `MAX_ITEMS`: kuniga nechta imkoniyat (hozir 5).
- `MIN_RELEVANCE`: AI bahosi chegarasi (hozir 6/10; ko'proq xabar xohlasangiz 5 qiling).

Kompyuteringizda sinash: `pip install -r requirements.txt`, keyin `python -m opportunity_agent --dry`
(xabarni yubormay, ekranga chiqaradi; AI uchun `GEMINI_API_KEY` muhit o'zgaruvchisi kerak).

## Bilib qo'ying
- AI faqat topilgan sahifa matniga tayanadi, topilmagan ma'lumotga "noma'lum" yozadi. Muddat va shartlarni
  baribir rasmiy sahifadan tasdiqlang.
- GitHub rejalashtirilgan ishni ba'zan 10-60 daqiqa kechiktiradi.
- Bepul AI limitlari o'zgarishi mumkin. Gemini ishlamasa Groq'ga o'tadi, ikkalasi ham bo'lmasa agent
  sarlavha va havolalarni "AI'siz" rejimida yuboradi.
- Bepul veb-qidiruv (DuckDuckGo) ba'zan GitHub serverlarini cheklaydi. Shunda faqat RSS manbalar ishlaydi.
