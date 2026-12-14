"""
HAMMA SOZLAMALAR SHU YERDA. Kodni tushunmasangiz ham, shu faylni tahrirlash kifoya.

Maxfiy kalitlar (token, parol) bu faylga YOZILMAYDI: ular GitHub Secrets'da turadi.
"""
import os

# ---------------------------------------------------------------- Umumiy
MAX_ITEMS = 5            # kuniga eng ko'pi bilan nechta imkoniyat yuboriladi
MIN_RELEVANCE = 6        # AI bahosi (0-10) shundan past bo'lsa, yuborilmaydi
MAX_CANDIDATES = 18      # AI'ga tekshirish uchun yuboriladigan nomzodlar soni
UTC_OFFSET_HOURS = 5     # sana ko'rsatish uchun (Toshkent UTC+5)
SEEN_DAYS = 120          # ko'rilgan e'lonlar shuncha kun eslab qolinadi

# ---------------------------------------------------------------- Yo'nalishlar
# Matnda shu so'zlardan biri uchrasa, e'lon sizning sohangizga tegishli deb olinadi.
# MUHIM: asosiy sohangizni shu yerda o'zingiz tekshiring va to'g'rilang.
CORE = [
    "aeroelastic", "flutter", "aeroservoelastic", "structural dynamics",
    "fluid-structure", "fluid structure", "vibration", "aerospace structure",
    "aerodynamic", "solid mechanics", "computational mechanics",
    "mechanical engineering", "aerospace engineering", "aeronautic",
]

# Siz tanlagan yaqin yo'nalishlar
ADJACENT = [
    # sun'iy intellekt va mashinaviy o'rganish mexanikada
    "physics-informed", "scientific machine learning", "surrogate model",
    "machine learning for mechanics", "reduced-order model", "reduced order model",
    # boshqaruv va aktiv flutter bostirish
    "flutter suppression", "active control", "vibration control", "control theory",
    # strukturaviy monitoring, raqamli egizak
    "structural health monitoring", "digital twin", "damage detection",
    # kosmik tizimlar va yangi aviatsiya
    "space system", "spacecraft", "satellite", "uav", "drone", "evtol",
    "urban air mobility", "advanced air mobility", "unmanned aircraft",
]

# Men qo'shgan qo'shimcha yaqin yo'nalishlar (keraksizini o'chirib tashlang)
ADJACENT_EXTRA = [
    "multidisciplinary design optimization", "uncertainty quantification",
    "nonlinear dynamics", "composite structure", "wind turbine",
    "wind engineering", "hypersonic", "morphing", "energy harvesting",
    "computational fluid dynamics", "finite element",
]

# Imkoniyat turi so'zlari: kamida bittasi bo'lishi kerak
TYPE_WORDS = [
    "phd", "ph.d", "doctoral", "doctorate", "studentship", "internship", "intern ",
    "traineeship", "summer school", "winter school", "conference", "call for papers",
    "cfp", "symposium", "workshop", "scholarship", "fellowship", "postdoc",
    "post-doc", "visiting researcher", "visiting scholar", "visiting professor",
    "research assistant", "research associate", "erasmus", "daad", "fulbright",
    "marie", "msca", "humboldt", "staff mobility", "teaching fellow",
]

# Bunday so'z bo'lsa e'lon tashlab yuboriladi (masalan, Flutter dasturlash tili)
NEGATIVE = [
    "flutter developer", "flutter app", "flutter mobile", "flutter engineer",
    "dart ", "high school", "highschool", "kindergarten",
]

# ---------------------------------------------------------------- Manbalar
# RSS lentalar. DIQQAT: bu manzillarni men sandbox'dan tekshira olmadim.
# Ishlamaganini agent o'zi o'tkazib yuboradi va xabar oxirida "Manbalar: 5/8" deb yozadi.
FEEDS = [
    ("Scholars4Dev", "https://www.scholars4dev.com/feed/"),
    ("Opportunity Desk", "https://opportunitydesk.org/feed/"),
    ("WikiCFP engineering", "http://www.wikicfp.com/cfp/rss?cat=engineering"),
    ("WikiCFP control", "http://www.wikicfp.com/cfp/rss?cat=control"),
    ("WikiCFP robotics", "http://www.wikicfp.com/cfp/rss?cat=robotics"),
    ("jobs.ac.uk engineering", "https://www.jobs.ac.uk/jobs/engineering-and-technology/?format=rss"),
]
FEED_MAX_AGE_DAYS = 30

# Veb-qidiruv (DuckDuckGo, bepul, kalitsiz). Har kuni navbatdagi so'rovlar ishlatiladi,
# shunda bir necha kunda hamma yo'nalish aylanib chiqadi.
SEARCH_TOPICS = [
    "aeroelasticity", "flutter suppression active control", "structural dynamics",
    "fluid-structure interaction", "machine learning computational mechanics",
    "structural health monitoring", "digital twin aerospace", "eVTOL urban air mobility",
    "spacecraft structures", "UAV drone aerodynamics",
]
SEARCH_FORMS = [
    "PhD position {t} 2027",
    "research internship {t} summer 2027",
    "{t} conference call for papers 2027",
    "{t} summer school 2027 scholarship",
]
SEARCHES_PER_DAY = 12
SEARCH_RESULTS_EACH = 8

# ---------------------------------------------------------------- AI (bepul)
GEMINI_MODELS = ["gemini-flash-latest", "gemini-flash-lite-latest"]
GROQ_MODEL = "llama-3.3-70b-versatile"
LLM_BATCH = 6            # bitta so'rovda nechta nomzod tekshiriladi
LLM_TIMEOUT = 60

# ---------------------------------------------------------------- Maxfiy kalitlar (env'dan)
def env(name: str) -> str:
    return (os.environ.get(name) or "").strip()
