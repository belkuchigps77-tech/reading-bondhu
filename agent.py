"""
Reading Bondhu — হ্যান্ডমেড ক্রাফট শপ AI এজেন্ট
৫টা প্রোডাক্ট, সব ৳৪৫ করে। মিনিমাম অর্ডার ৪ পিস।
ডেলিভারি: ঢাকার ভেতর ৳৭০, বাইরে ৳১০০।
পেমেন্ট: ক্যাশ অন ডেলিভারি + bKash — দুটোই আছে।
প্রোডাক্ট সম্পর্কে যেকোনো তথ্য চ্যাটেই জানতে পারবে।
"""
import difflib
import json
import os
import re
import sqlite3
import urllib.request
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "orders.db")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
BKASH_NUMBER = os.environ.get("BKASH_NUMBER", "01925921704").strip()
WHATSAPP_NUMBER = "01925921704"
GEMINI_MODEL = "gemini-3.5-flash-lite"

PRODUCTS = [
    {
        "id": "strawberry",
        "name": "স্ট্রবেরি পুঁতির কিচেইন",
        "price": 45,
        "keywords": ["স্ট্রবেরি", "strawberry", "strawbery", "stobery", "stroberi", "straw", "strob"],
        "desc": "লাল পুঁতি দিয়ে বোনা মিষ্টি স্ট্রবেরি, সবুজ পাতা সহ।",
        "material": "লাল পুঁতি + সবুজ পাতা",
    },
    {
        "id": "grape",
        "name": "সবুজ আঙুর গুচ্ছ চার্ম",
        "price": 45,
        "keywords": ["আঙুর", "grape", "সবুজ আঙুর", "angur", "aangur", "angoor", "grap"],
        "desc": "স্বচ্ছ সবুজ পুঁতি দিয়ে বানানো ঝকঝকে আঙুরের গুচ্ছ।",
        "material": "স্বচ্ছ সবুজ পুঁতি",
    },
    {
        "id": "pink-flower",
        "name": "গোলাপি উলের ফুল কিচেইন",
        "price": 45,
        "keywords": ["গোলাপি", "pink", "গোলাপি ফুল", "golapi", "gulapi", "golap", "pink ful"],
        "desc": "উলের সুতা দিয়ে বোনা ফুল, মাঝখানে ঝকঝকে ধাতব বল।",
        "material": "গোলাপি উলের সুতা + ধাতব বল",
    },
    {
        "id": "star-pearl",
        "name": "তারা মুক্তার কিচেইন",
        "price": 45,
        "keywords": ["তারা", "মুক্তা", "star", "pearl", "tara", "mukta", "mukto", "mukti", "star pearl"],
        "desc": "সাদা মুক্তা আর লাল পুঁতির তারা, সোনালি রিং সহ।",
        "material": "সাদা মুক্তা + লাল পুঁতি + সোনালি রিং",
    },
    {
        "id": "purple-flower",
        "name": "বেগুনি উলের ফুল চার্ম",
        "price": 45,
        "keywords": ["বেগুনি", "purple", "বেগুনি ফুল", "beguni", "begun", "purple ful"],
        "desc": "বেগুনি উলের ফুল, লম্বা ঝুলন্ত সুতার ডিজাইন।",
        "material": "বেগুনি উলের সুতা",
    },
]

PRICE = 45
MIN_QTY = 4
DELIVERY = {"inside_dhaka": 70, "outside_dhaka": 100}

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

def bn_to_en(text):
    return text.translate(BN_DIGITS)

def list_products_text():
    lines = ["আমাদের ৫টা হ্যান্ডমেড প্রোডাক্ট আছে, সবগুলোই ৳৪৫ করে:"]
    for i, p in enumerate(PRODUCTS, 1):
        lines.append(f"{i}. {p['name']} — ৳৪৫\n   {p['desc']}")
    lines.append(f"মিনিমাম অর্ডার {MIN_QTY} পিস। ডেলিভারি ঢাকার ভেতর ৳৭০, বাইরে ৳১০০।")
    lines.append("অর্ডার করতে লিখুন, যেমন: 'স্ট্রবেরি কিচেইন ২টা চাই'")
    return "\n".join(lines)

def find_product(text):
    # যেটা লেখায় আগে এসেছে সেটাই নাও — "strawberry na, angur chai" হলে আঙুর
    low = text.lower()
    best = None
    best_pos = None
    for p in PRODUCTS:
        for kw in p["keywords"]:
            pos = low.find(kw.lower())
            if pos != -1 and (best_pos is None or pos < best_pos):
                best = p
                best_pos = pos
    if best:
        return best
    # বানান ভুল হলেও বোঝো — fuzzy match (সাধারণ শব্দ যেমন etar বাদ দিয়ে)
    tokens = re.findall(r"[a-z]+", low)
    stop = {"etar", "eta", "eitar", "dam", "koto", "ta", "tar", "oita", "eita", "ar", "ki", "kemon"}
    for tok in tokens:
        if tok in stop or len(tok) < 4:
            continue
        for p in PRODUCTS:
            for kw in p["keywords"]:
                if kw.isascii() and difflib.SequenceMatcher(None, tok, kw.lower()).ratio() >= 0.8:
                    return p
    return None

def find_all_products(text):
    """লেখায় থাকা সব প্রোডাক্ট, লেখার ক্রমে — প্রতিটার পাশের সংখ্যাসহ।"""
    low = text.lower()
    found = []
    for p in PRODUCTS:
        for kw in p["keywords"]:
            pos = low.find(kw.lower())
            if pos != -1:
                # "strawberry na, angur chai" — 'na'-র আগেরটা বাদ
                after_kw = low[pos + len(kw):pos + len(kw) + 6]
                if re.search(r"\bna\b", after_kw):
                    break
                # সংখ্যাটা প্রোডাক্টের আগে ("4ta strawberry") বা পরে ("strawberry 4ta") থাকতে পারে
                seg_after = low[pos:pos + 40]
                seg_before = low[max(0, pos - 20):pos]
                q = parse_qty(seg_after) or parse_qty(seg_before)
                found.append((pos, p, q))
                break
    found.sort(key=lambda x: x[0])
    # একই প্রোডাক্ট দুবার এলে একবারই রাখো
    seen = set()
    out = []
    for _, p, q in found:
        if p["id"] not in seen:
            seen.add(p["id"])
            out.append((p, q))
    return out

ORDINALS = [
    (["prothom", "প্রথম", "1st", "1 number", "first"], 0),
    (["ditiyo", "দ্বিতীয়", "2nd", "2 number", "second"], 1),
    (["tritiyo", "তৃতীয়", "3rd", "3 number", "third"], 2),
    (["choturtho", "চতুর্থ", "4th", "4 number", "fourth"], 3),
    (["panchom", "পঞ্চম", "5th", "5 number", "fifth", "sesher", "শেষের"], 4),
]

def ordinal_product(low):
    for words, idx in ORDINALS:
        if any(w in low for w in words):
            return PRODUCTS[idx]
    return None

def parse_qty(text):
    text = bn_to_en(text)
    m = re.search(r"(\d+)\s*(?:টা|টি|পিস|pcs|piece)?", text)
    if m:
        try:
            return int(m.group(1))
        except ValueError:
            return None
    # 'একটা', 'দুইটা' ইত্যাদি — বাংলা + রোমান বাংলা
    words = {"এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5, "ছয়": 6, "সাত": 7, "আট": 8, "নয়": 9, "দশ": 10,
             "ekta": 1, "ek": 1, "duita": 2, "duta": 2, "dui": 2, "tinta": 3, "tin": 3, "charta": 4, "char": 4,
             "pachta": 5, "pach": 5, "choyta": 6, "satta": 7, "atta": 8, "noyta": 9, "doshta": 10}
    low = text.lower()
    for w, n in words.items():
        if w in low:
            return n
    return None

def ask_gemini(user_message):
    if not GEMINI_API_KEY:
        return None
    catalog = "\n".join([f"- {p['name']}: ৳{p['price']}. {p['desc']} উপাদান: {p['material']}." for p in PRODUCTS])
    prompt = (
        "তুমি Reading Bondhu হ্যান্ডমেড শপের বাংলা AI সহকারী। "
        "শুধু নিচের ক্যাটালগের তথ্য দিয়েই প্রোডাক্ট সম্পর্কে উত্তর দাও, আন্দাজে কিছু বলো না। "
        f"ক্যাটালগ:\n{catalog}\n"
        f"মিনিমাম অর্ডার {MIN_QTY} পিস, ডেলিভারি ঢাকার ভেতর ৳৭০, বাইরে ৳১০০। "
        "পেমেন্ট: ক্যাশ অন ডেলিভারি আর bKash দুটোই আছে।\n"
        f"কাস্টমারের প্রশ্ন: {user_message}"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        parts = data["candidates"][0]["content"]["parts"]
        texts = [p.get("text", "") for p in parts if isinstance(p, dict) and p.get("text")]
        return " ".join(texts).strip() or None
    except Exception:
        return None

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id TEXT UNIQUE, customer_name TEXT, phone TEXT, address TEXT,
        zone TEXT, payment TEXT, items TEXT, total INTEGER,
        delivery_charge INTEGER, grand_total INTEGER,
        status TEXT, created_at TEXT)""")
    conn.commit()
    conn.close()

def save_order(sess):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    order_id = f"RB-{1001 + count}"
    total = sum(item["qty"] * PRICE for item in sess["cart"])
    delivery = DELIVERY[sess["zone"]]
    grand = total + delivery
    conn.execute(
        "INSERT INTO orders (order_id, customer_name, phone, address, zone, payment, items, total, delivery_charge, grand_total, status, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (order_id, sess.get("name", ""), sess.get("phone", ""), sess.get("address", ""),
         sess["zone"], sess["payment"], json.dumps(sess["cart"], ensure_ascii=False),
         total, delivery, grand, "Confirmed", datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    conn.close()
    return order_id, total, delivery, grand

def cart_text(cart):
    lines = []
    for item in cart:
        lines.append(f"- {item['name']} x {item['qty']} = ৳{item['qty'] * PRICE}")
    return "\n".join(lines)

# সেশন: একেকজন কাস্টমারের চ্যাটের অবস্থা
SESSIONS = {}

def new_session():
    return {"stage": "idle", "cart": [], "name": "", "phone": "", "address": "", "zone": "", "payment": "", "trx": "", "last_product": ""}

def get_product_by_id(pid):
    for p in PRODUCTS:
        if p["id"] == pid:
            return p
    return None

def _has(low, *words):
    return any(w in low for w in words)

def _norm(text):
    # যেকোনো লেখা একই রূপে আনা — ছোট হাতের, যতিচিহ্ন ছাড়া
    t = bn_to_en(text.lower())
    t = re.sub(r"[^a-z0-9\u0980-\u09ff ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()

DELIVERY_TEXT = (
    "ডেলিভারি চার্জ: ঢাকার ভেতর ৳৭০, ঢাকার বাইরে ৳১০০।\n"
    "কতদিনে পৌঁছাবে সেটা শপের পেজে দেওয়া নেই — অর্ডারের সময় WhatsApp-এ (01925921704) জেনে নিতে পারবেন।"
)
PAYMENT_TEXT = (
    "পেমেন্ট দুইভাবে করা যাবে:\n"
    "১. ক্যাশ অন ডেলিভারি\n"
    "২. bKash — নম্বর 01925921704\n"
    "bKash করলে TrxID টা পাঠাতে হবে।"
)
ORDER_STEPS_TEXT = (
    "অর্ডার করতে এভাবে লিখুন:\n"
    "১. প্রোডাক্টের নাম আর কয় পিস চাই — যেমন 'স্ট্রবেরি কিচেইন ৪টা চাই'\n"
    "২. তারপর 'শেষ' লিখুন\n"
    "৩. নাম, মোবাইল নম্বর আর ঠিকানা দিন\n"
    "৪. ঢাকার ভেতরে নাকি বাইরে জানান, পেমেন্ট বেছে নিন, 'হ্যাঁ' লিখে কনফার্ম করুন।\n"
    f"মিনিমাম অর্ডার {MIN_QTY} পিস। সব প্রোডাক্ট ৳৪৫ করে।"
)

def answer_general(low, prod):
    """যেকোনো ভাষায় লেখা সাধারণ প্রশ্নের উত্তর — Gemini ছাড়াই, ক্যাটালগ থেকে।"""
    # ডেলিভারি
    if _has(low, "delivery", "deliver", "delivary", "ডেলিভারি", "পৌঁছ", "পৌছ", "koto din", "din lagbe", "kobe pabo", "kobe asbe", "courier", "কুরিয়ার", "pathate", "pouchabe", "delivery charge", "delivery koto"):
        return DELIVERY_TEXT
    # পেমেন্ট
    if _has(low, "payment", "pay", "bkash", "bikash", "cash", "cod", "ক্যাশ", "বিকাশ", "পেমেন্ট", "taka dibo", "payment ki", "kivabe pay", "taka kivabe"):
        return PAYMENT_TEXT
    # কীভাবে অর্ডার করবো
    if _has(low, "kivabe order", "kivabe kinbo", "kivabe nibo", "how to order", "order korbo", "order korte", "order korar", "kivabe kinte", "order kivabe", "order system", "kinbo kivabe", "kivabe pabo") or ("how" in low and "order" in low):
        return ORDER_STEPS_TEXT
    # মিনিমাম অর্ডার
    if _has(low, "minimum", "minimam", "kompokkhe", "কমপক্ষে", "সর্বনিম্ন", "minimum order", "koto pis", "koto ta lagbe", "koy pis", "koyta lagbe"):
        return f"মিনিমাম অর্ডার {MIN_QTY} পিস। ৪ পিসের কম অর্ডার করা যাবে না। সব প্রোডাক্ট ৳৪৫ করে।"
    # যোগাযোগ / WhatsApp
    if _has(low, "whatsapp", "contact", "যোগাযোগ", "ফোন নম্বর", "phone number", "mobile number", "kothay jogajog", "call korbo"):
        return "WhatsApp-এ যোগাযোগ করতে পারেন: 01925921704। অর্ডারের যেকোনো বিষয়ে এখানে লিখলেও হবে।"
    # ধন্যবাদ / বিদায়
    if _has(low, "dhonnobad", "dhonnobad", "thank", "thanks", "ধন্যবাদ", "shukriya"):
        return "আপনাকেও ধন্যবাদ! আর কিছু জানতে চাইলে লিখুন।"
    if _has(low, "bye", "allah hafez", "আল্লাহ হাফেজ", "valo thakben"):
        return "আল্লাহ হাফেজ! আবার আসবেন।"
    # তুমি কে / কেমন আছো
    if _has(low, "tumi ke", "tomar nam ki", "tumar nam ki", "who are you", "kemon acho", "kemon achen", "তুমি কে", "তোমার নাম কি"):
        return "আমি Reading Bondhu-র সহকারী। প্রোডাক্ট সম্পর্কে যেকোনো প্রশ্ন করতে পারেন, অর্ডারও করতে পারবেন।"
    # কোনটা ভালো / সুন্দর — সুপারিশ
    if _has(low, "kon ta valo", "konta valo", "kon ta sundor", "konta sundor", "sobcheye valo", "sobcheye sundor", "best konta", "which is best", "konta nibo", "konta kinbo"):
        return (
            "সবগুলোই হ্যান্ডমেড আর ৳৪৫ করে, কোনটা বেশি সুন্দর সেটা পছন্দের ব্যাপার।\n"
            "অনেকেই প্রথমে স্ট্রবেরি পুঁতির কিচেইনটা নেন।\n\n" + list_products_text()
        )
    # দাম — প্রোডাক্টসহ
    if prod and _has(low, "dam", "price", "koto", "taka", "rate", "cost", "দাম", "কত", "daam", "kotho"):
        return f"{prod['name']} — ৳{prod['price']}\n{prod['desc']}\nউপাদান: {prod['material']}\nমিনিমাম অর্ডার {MIN_QTY} পিস।"
    # দাম — প্রোডাক্ট ছাড়া (সবগুলোর দাম)
    if _has(low, "dam koto", "price koto", "koto taka", "dam ki", "price ki", "sob dam", "dam kotho", "koto kore", "price kot"):
        return "সব প্রোডাক্টের দাম একই — ৳৪৫ পিস।\n\n" + list_products_text()
    # কেমন / কী দিয়ে বানানো — প্রোডাক্টসহ
    if prod and _has(low, "kemon", "kemom", "dekhte", "kiser", "ki diye", "কেমন", "কি দিয়ে", "কী দিয়ে", "উপাদান", "material", "bistarito", "বিস্তারিত", "details", "detail", "info", "information", "colour", "color", "rong", "rang", "রং", "রঙ"):
        return f"{prod['name']} — ৳{prod['price']}\n{prod['desc']}\nউপাদান: {prod['material']}\nমিনিমাম অর্ডার {MIN_QTY} পিস। অর্ডার করতে লিখুন, যেমন: '{prod['name']} ২টা চাই'"
    # ফুল / কিচেইন — কোনটা, সেটা না বললে দুটো ফুলই দেখাও
    if _has(low, "ful", "flower", "phul", "ফুল") and not prod:
        return "ফুলের দুটো ডিজাইন আছে:\n১. গোলাপি উলের ফুল কিচেইন — ৳৪৫\n২. বেগুনি উলের ফুল চার্ম — ৳৪৫\nকোনটা চান? নামটা লিখুন, যেমন 'গোলাপি ফুল'।"
    return None

def reply(user_message, session_id="default"):
    text_raw = user_message.strip()
    text = bn_to_en(text_raw)
    text_low = text.lower()
    sess = SESSIONS.setdefault(session_id, new_session())

    # প্রোডাক্ট লিস্ট চাইলে — যেকোনো অবস্থায় (বাংলা + রোমান বাংলা + English)
    list_words = [
        "কী কী আছে", "কি কি আছে", "প্রোডাক্ট", "লিস্ট", "তালিকা", "সবগুলো দেখাও", "ক্যাটালগ",
        "কি আছে", "কী আছে", "কি কি", "কী কী",
        "ki ki product", "kiki product", "ki product", "product ache", "product ase",
        "tomar kache", "tumar kache", "ki ki ache", "ki ache", "kache ki",
        "what products", "show products", "product list", "all products", "ki ki ase",
    ]
    if "cart" not in text_low and (any(w in text for w in list_words) or any(w in text_low for w in list_words) or text_low.strip() in ("product", "products")):
        return list_products_text()

    # সালাম / শুরু
    if sess["stage"] == "idle" and any(w in text for w in ["সালাম", "হ্যালো", "হাই", "আসসালামু", "অর্ডার করতে চাই", "কিনতে চাই"]):
        sess["stage"] = "choosing"
        return "আসসালামু আলাইকুম! Reading Bondhu-তে স্বাগতম।\n\n" + list_products_text()

    # প্রোডাক্ট সম্পর্কে তথ্য — দাম, কেমন, কী দিয়ে বানানো (বাংলা + রোমান বাংলা + English)
    prod = find_product(text)
    if prod:
        sess["last_product"] = prod["id"]
    # "এটার দাম কত?" — আগের প্রোডাক্টটাই বোঝায়
    this_words = ["এটার", "এটা", "এইটা", "etar", "eta", "eitar", "ei ta", "this one", "its ", "it "]
    if not prod and (any(w in text for w in this_words) or any(w in text_low for w in this_words)):
        if sess.get("last_product"):
            prod = get_product_by_id(sess["last_product"])
        elif any(w in text for w in ["দাম", "কত"]) or any(w in text_low for w in ["dam", "koto", "price"]):
            return "কোনটার দাম জানতে চান? প্রোডাক্টের নামটা লিখুন, যেমন 'স্ট্রবেরি কিচেইন'।\n\n" + list_products_text()
    # ক্রমিক উল্লেখ — "প্রথমটা", "দ্বিতীয়টা", "2nd ta"
    if not prod:
        prod = ordinal_product(_norm(text_raw))
        if prod:
            sess["last_product"] = prod["id"]
    qty = parse_qty(text)
    # মোট হিসাব — "4ta nile koto hobe?", "mot koto?"
    if sess["stage"] in ("idle", "choosing") and _has(_norm(text_raw), "koto hobe", "mot koto", "total koto", "koto taka hobe", "koto lagbe", "koto porbe"):
        items = find_all_products(text)
        if not items and prod:
            items = [(prod, qty)]
        if not items and sess["cart"]:
            items = [(get_product_by_id(i["id"]), i["qty"]) for i in sess["cart"]]
        if items:
            total = sum((q or 1) * PRICE for _, q in items)
            lines = [f"- {p['name']} x {q or 1} = ৳{(q or 1) * PRICE}" for p, q in items]
            return (
                "হিসাব:\n" + "\n".join(lines) +
                f"\nপ্রোডাক্ট মোট: ৳{total}\n"
                f"ডেলিভারি: ঢাকার ভেতর ৳৭০, বাইরে ৳১০০\n"
                f"সর্বমোট: ঢাকার ভেতর ৳{total + 70}, বাইরে ৳{total + 100}"
            )
    # কার্ট দেখা / খালি করা / একটা বাদ দেওয়া
    if sess["stage"] in ("idle", "choosing"):
        low_n = _norm(text_raw)
        if _has(low_n, "cart dekhao", "cart e ki ache", "cart ki ache", "show cart", "amar cart", "cart ta dekhao"):
            if not sess["cart"]:
                return "কার্ট এখন খালি। প্রোডাক্টের নাম লিখে যোগ করুন।\n\n" + list_products_text()
            return f"আপনার কার্ট:\n{cart_text(sess['cart'])}\n\nশেষ করতে 'শেষ' লিখুন।"
        if _has(low_n, "cart khali", "cart clear", "cart khali koro", "sob bad dao", "cancel order"):
            sess["cart"] = []
            return "কার্ট খালি করে দিলাম। নতুন করে অর্ডার করতে প্রোডাক্টের নাম লিখুন।"
        if prod and _has(low_n, "bad dao", "bad daw", "remove", "sorai dao", "lagbe na"):
            sess["cart"] = [i for i in sess["cart"] if i["id"] != prod["id"]]
            if not sess["cart"]:
                return f"{prod['name']} বাদ দিলাম। কার্ট এখন খালি।"
            return f"{prod['name']} বাদ দিলাম।\n\nআপনার কার্ট:\n{cart_text(sess['cart'])}"
    # অর্ডার স্ট্যাটাস — "RB-1001 er status ki?"
    m_status = re.search(r"rb[-\s]?(\d+)", _norm(text_raw))
    if m_status:
        try:
            init_db()
            conn = sqlite3.connect(DB_PATH)
            row = conn.execute("SELECT order_id, status, grand_total FROM orders WHERE order_id = ?", (f"RB-{m_status.group(1)}",)).fetchone()
            conn.close()
            if row:
                return f"অর্ডার {row[0]} — স্ট্যাটাস: {row[1]}। সর্বমোট ছিল ৳{row[2]}।"
            return f"অর্ডার RB-{m_status.group(1)} খুঁজে পেলাম না। অর্ডার নম্বরটা ঠিক আছে কি?"
        except Exception:
            pass
    # অ্যাডভান্সড বোঝাপড়া — যেকোনো ভাষায় লেখা সাধারণ প্রশ্ন, Gemini ছাড়াই
    if sess["stage"] in ("idle", "choosing"):
        gen = answer_general(_norm(text_raw), prod)
        if gen:
            return gen
    info_words = [
        "কেমন", "তথ্য", "বিবরণ", "বিস্তারিত", "কী দিয়ে", "কি দিয়ে", "উপাদান", "দাম কত", "কত টাকা", "ছবি",
        "দাম", "কত", "রং", "রঙ",
        "kemon", "kemom", "dam", "koto", "price", "details", "detail", "bistarito",
        "info", "information", "material", "colour", "color", "rong", "rang", "dekhte", "kiser", "kivabe",
    ]
    is_info = ("?" in text_raw) or any(w in text for w in info_words) or any(w in text_low for w in info_words)
    order_words = ["চাই", "অর্ডার", "কিনতে", "দাও", "দিন", "chai", "order", "kinbo", "daw", "dao", "lagbe", "nibo", "nite"]
    is_order = any(w in text for w in order_words) or any(w in text_low for w in order_words)
    if prod and sess["stage"] in ("idle", "choosing") and is_info and not (is_order and qty is not None):
        gemini_ans = ask_gemini(text_raw)
        if gemini_ans:
            return gemini_ans
        return f"{prod['name']} — ৳{prod['price']}\n{prod['desc']}\nউপাদান: {prod['material']}\nমিনিমাম অর্ডার {MIN_QTY} পিস। অর্ডার করতে লিখুন, যেমন: '{prod['name']} ২টা চাই'"

    # প্রোডাক্ট + অর্ডারের ইচ্ছা / সংখ্যা দিলে কার্টে যোগ — শুধু নাম বললেই কার্টে যোগ হবে না
    # এক মেসেজে একাধিক প্রোডাক্টও যোগ হবে — "strawberry 2ta ar angur 2ta chai"
    if prod and sess["stage"] in ("idle", "choosing") and (is_order or qty is not None):
        multi = find_all_products(text)
        to_add = multi if multi else [(prod, qty)]
        added = []
        for p, q in to_add:
            qq = q if q else 1
            found = False
            for item in sess["cart"]:
                if item["id"] == p["id"]:
                    item["qty"] += qq
                    found = True
            if not found:
                sess["cart"].append({"id": p["id"], "name": p["name"], "qty": qq})
            added.append(f"{p['name']} {qq}টা")
        sess["stage"] = "choosing"
        total_qty = sum(i["qty"] for i in sess["cart"])
        return (
            f"ঠিক আছে, {', '.join(added)} যোগ করলাম।\n\n"
            f"আপনার কার্ট:\n{cart_text(sess['cart'])}\nমোট {total_qty} পিস।\n\n"
            "আরও কিছু নিতে চাইলে প্রোডাক্টের নাম লিখুন। শেষ করতে 'শেষ' লিখুন।"
        )

    # কার্ট শেষ করা
    if sess["stage"] == "choosing" and any(w in text for w in ["শেষ", "আর না", "চেকআউট", "অর্ডার করুন", "অর্ডার করবো", "কনফার্ম"]):
        if not sess["cart"]:
            return "কার্ট খালি। প্রথমে একটা প্রোডাক্ট বেছে নিন।\n\n" + list_products_text()
        total_qty = sum(i["qty"] for i in sess["cart"])
        if total_qty < MIN_QTY:
            return f"মিনিমাম অর্ডার {MIN_QTY} পিস। আপনি এখন {total_qty} পিস নিয়েছেন। আরও {MIN_QTY - total_qty} পিস যোগ করুন।"
        sess["stage"] = "name"
        return f"আপনার কার্ট:\n{cart_text(sess['cart'])}\n\nঅর্ডার কনফার্ম করতে আপনার নামটা লিখুন।"

    # ধাপ: নাম
    if sess["stage"] == "name":
        sess["name"] = text_raw.strip()
        sess["stage"] = "phone"
        return f"ধন্যবাদ {sess['name']}। এবার আপনার মোবাইল নম্বরটা দিন (যেমন 01XXXXXXXXX)।"

    # ধাপ: ফোন
    if sess["stage"] == "phone":
        digits = re.sub(r"\D", "", bn_to_en(text_raw))
        if len(digits) == 11 and digits.startswith("01"):
            sess["phone"] = digits
            sess["stage"] = "address"
            return "ঠিক আছে। এবার আপনার পুরো ঠিকানাটা লিখুন।"
        return "নম্বরটা ঠিক মনে হচ্ছে না। ১১ সংখ্যার মোবাইল নম্বর দিন, যেমন 01XXXXXXXXX।"

    # ধাপ: ঠিকানা
    if sess["stage"] == "address":
        sess["address"] = text_raw.strip()
        sess["stage"] = "zone"
        return "ঠিকানাটা পেলাম। ডেলিভারি কি ঢাকার ভেতরে, নাকি ঢাকার বাইরে?"

    # ধাপ: ঢাকা ভেতর/বাইরে
    if sess["stage"] == "zone":
        if "ভেতর" in text or "ভিতর" in text or "ঢাকায়" in text:
            sess["zone"] = "inside_dhaka"
        elif "বাইরে" in text:
            sess["zone"] = "outside_dhaka"
        else:
            return "ঢাকার ভেতরে হলে 'ঢাকার ভেতরে' লিখুন, বাইরে হলে 'ঢাকার বাইরে' লিখুন।"
        sess["stage"] = "payment"
        zone_text = "ঢাকার ভেতরে" if sess["zone"] == "inside_dhaka" else "ঢাকার বাইরে"
        delivery = DELIVERY[sess["zone"]]
        return f"ঠিক আছে, {zone_text} — ডেলিভারি চার্জ ৳{delivery}।\n\nপেমেন্ট কেমন করবেন?\n১. ক্যাশ অন ডেলিভারি\n২. bKash\n\n'ক্যাশ' অথবা 'bKash' লিখুন।"

    # ধাপ: পেমেন্ট — দুটো অপশনই আছে
    if sess["stage"] == "payment":
        if "bKash" in text_raw or "বিকাশ" in text or "bkash" in text.lower():
            sess["payment"] = "bKash"
            sess["stage"] = "trx"
            return (
                f"bKash নম্বর: {BKASH_NUMBER}\n"
                "এই নম্বরে পেমেন্ট করে TrxID টা এখানে পাঠান।\n"
                "TrxID না থাকলে 'পরে দেবো' লিখুন, WhatsApp-এও পাঠাতে পারবেন।"
            )
        if "ক্যাশ" in text or "cash" in text.lower() or "ডেলিভারি" in text:
            sess["payment"] = "Cash on Delivery"
            sess["stage"] = "confirm"
            total = sum(i["qty"] * PRICE for i in sess["cart"])
            delivery = DELIVERY[sess["zone"]]
            return (
                "অর্ডারের সারাংশ:\n"
                f"{cart_text(sess['cart'])}\n"
                f"প্রোডাক্ট মোট: ৳{total}\nডেলিভারি: ৳{delivery}\n"
                f"সর্বমোট: ৳{total + delivery}\n"
                f"নাম: {sess['name']}, মোবাইল: {sess['phone']}\nঠিকানা: {sess['address']}\n"
                "পেমেন্ট: ক্যাশ অন ডেলিভারি\n\n"
                "কনফার্ম করতে 'হ্যাঁ' লিখুন, বদলাতে চাইলে 'না' লিখুন।"
            )
        return "পেমেন্ট 'ক্যাশ' (ক্যাশ অন ডেলিভারি) অথবা 'bKash' — যেকোনো একটা লিখুন।"

    # bKash TrxID ধাপ
    if sess["stage"] == "trx":
        if text_raw.strip() not in ("পরে দেবো", "পরে দিবো"):
            sess["trx"] = text_raw.strip()
        sess["stage"] = "confirm"
        total = sum(i["qty"] * PRICE for i in sess["cart"])
        delivery = DELIVERY[sess["zone"]]
        trx_line = f"bKash TrxID: {sess['trx']}\n" if sess.get("trx") else "bKash TrxID: পরে দেওয়া হবে\n"
        return (
            "অর্ডারের সারাংশ:\n"
            f"{cart_text(sess['cart'])}\n"
            f"প্রোডাক্ট মোট: ৳{total}\nডেলিভারি: ৳{delivery}\n"
            f"সর্বমোট: ৳{total + delivery}\n"
            f"নাম: {sess['name']}, মোবাইল: {sess['phone']}\nঠিকানা: {sess['address']}\n"
            f"পেমেন্ট: bKash ({BKASH_NUMBER})\n{trx_line}\n"
            "কনফার্ম করতে 'হ্যাঁ' লিখুন, বদলাতে চাইলে 'না' লিখুন।"
        )

    # ধাপ: কনফার্ম
    if sess["stage"] == "confirm":
        if text.strip() in ("হ্যাঁ", "হ্যা", "yes", "হ্যাঁ করবো", "কনফার্ম"):
            order_id, total, delivery, grand = save_order(sess)
            pay_text = sess["payment"]
            if sess["payment"] == "bKash":
                pay_text += f" ({BKASH_NUMBER})"
            SESSIONS[session_id] = new_session()
            return (
                f"অর্ডার কনফার্ম হয়েছে! আপনার অর্ডার নম্বর: {order_id}\n\n"
                f"{cart_text(sess['cart'])}\n"
                f"প্রোডাক্ট মোট: ৳{total}\nডেলিভারি: ৳{delivery}\nসর্বমোট: ৳{grand}\n"
                f"পেমেন্ট: {pay_text}\n"
                f"আমরা WhatsApp-এ ({WHATSAPP_NUMBER}) জানিয়ে দেবো। ধন্যবাদ!"
            )
        if text.strip() in ("না", "no"):
            SESSIONS[session_id] = new_session()
            return "ঠিক আছে, অর্ডারটা বাতিল করলাম। নতুন করে অর্ডার করতে 'অর্ডার করতে চাই' লিখুন।"
        return "কনফার্ম করতে 'হ্যাঁ' লিখুন, বাতিল করতে 'না' লিখুন।"

    # অন্য যেকোনো প্রশ্ন — প্রোডাক্ট সম্পর্কে Gemini / ক্যাটালগ
    # যেকোনো ভাষায় (বাংলা / রোমান বাংলা / English) যেকোনো প্রশ্নের উত্তর দেওয়ার চেষ্টা করবে
    gen = answer_general(_norm(text_raw), prod)
    if gen:
        return gen
    if prod:
        return f"{prod['name']} — ৳{prod['price']}\n{prod['desc']}\nউপাদান: {prod['material']}"
    gemini_ans = ask_gemini(text_raw)
    if gemini_ans:
        return gemini_ans
    if sess["stage"] == "idle":
        return "আমি Reading Bondhu-র সহকারী। প্রোডাক্ট সম্পর্কে যেকোনো প্রশ্ন করতে পারেন — দাম, রং, উপাদান, ডেলিভারি, অর্ডার।\n\n" + list_products_text()
    return "বুঝতে পারিনি, আরেকবার লিখুন। প্রোডাক্ট দেখতে 'প্রোডাক্ট' লিখুন।"

if __name__ == "__main__":
    init_db()
    print("Reading Bondhu এজেন্ট চালু। বের হতে 'quit' লিখুন।")
    print("চেষ্টা করুন: স্ট্রবেরি কিচেইনটা কেমন?")
    while True:
        try:
            user_input = input("\nআপনি: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_input.lower() in ("quit", "exit", "বন্ধ"):
            break
        if user_input:
            print("\nএজেন্ট:", reply(user_input, "cli"))
