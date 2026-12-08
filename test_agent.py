"""Reading Bondhu এজেন্ট — ছোট টেস্ট। চালান: python test_agent.py"""
import os
os.environ.pop("GEMINI_API_KEY", None)
from agent import reply, SESSIONS

def check(cond, label):
    print(("PASS " if cond else "FAIL ") + label)
    assert cond, label

# ১. প্রোডাক্ট তথ্য
r = reply("স্ট্রবেরি কিচেইনটা কেমন?", "t1")
print("তথ্য:", r)
check("স্ট্রবেরি" in r and "৳45" in r, "প্রোডাক্ট তথ্য দেয়")

# ২. লিস্ট
r = reply("প্রোডাক্ট", "t1")
check("৫টা" in r and "৪৫" in r, "প্রোডাক্ট লিস্ট দেয়")

# ৩. মিনিমাম অর্ডার — ২ পিসে আটকাবে
reply("স্ট্রবেরি কিচেইন ২টা চাই", "t2")
r = reply("শেষ", "t2")
print("মিনিমাম:", r)
check("মিনিমাম" in r and ("৪ পিস" in r or "4 পিস" in r), "২ পিসে মিনিমাম অর্ডার আটকায়")

# ৪. পুরো অর্ডার — ক্যাশ অন ডেলিভারি
s = "t3"
reply("অর্ডার করতে চাই", s)
reply("স্ট্রবেরি কিচেইন ২টা চাই", s)
reply("তারা মুক্তার কিচেইন ২টা চাই", s)
r = reply("শেষ", s)
check("নাম" in r, "৪ পিস হলে নাম চায়")
reply("আদিল", s)
reply("01712345678", s)
reply("বনশ্রী, ঢাকা", s)
r = reply("ঢাকার ভেতরে", s)
print("পেমেন্ট ধাপ:", r)
check("ক্যাশ অন ডেলিভারি" in r and "bKash" in r, "দুটো পেমেন্ট অপশনই দেখায়")
r = reply("ক্যাশ", s)
print("সারাংশ:", r)
check("সর্বমোট: ৳250" in r, "মোট হিসাব ঠিক (৪x৪৫=১৮০ + ডেলিভারি ৭০ = ২৫০)")
r = reply("হ্যাঁ", s)
print("কনফার্ম:", r)
check("RB-" in r and "কনফার্ম হয়েছে" in r, "ক্যাশ অর্ডার কনফার্ম হয়")

# ৫. bKash অর্ডার
s = "t4"
reply("অর্ডার করতে চাই", s)
reply("গোলাপি উলের ফুল কিচেইন ৪টা চাই", s)
reply("শেষ", s)
reply("রহিম", s)
reply("01987654321", s)
reply("চট্টগ্রাম", s)
reply("ঢাকার বাইরে", s)
r = reply("bKash", s)
print("bKash ধাপ:", r)
check("bKash নম্বর" in r, "bKash নম্বর দেখায়")
reply("পরে দেবো", s)
r = reply("হ্যাঁ", s)
print("bKash কনফার্ম:", r)
check("RB-" in r and "bKash" in r, "bKash অর্ডার কনফার্ম হয়")

# ৬. রোমান বাংলা — প্রোডাক্ট লিস্ট
r = reply("Tomar kache ki ki product achey?", "t5")
print("রোমান লিস্ট:", r)
check("৫টা" in r and "৪৫" in r, "রোমান বাংলায় প্রোডাক্ট লিস্ট দেয়")

# ৭. রোমান বাংলা + English — দাম জানতে চাইলে তথ্য দেবে, কার্টে যোগ করবে না
r = reply("strawberry keychain er dam koto?", "t6")
print("রোমান দাম:", r)
check("স্ট্রবেরি" in r and "৳45" in r and "যোগ করলাম" not in r, "রোমান বাংলায় দাম জানালে তথ্য দেয়, কার্টে যোগ করে না")

# ৮. বিস্তারিত বললে তথ্য দেবে, কার্টে যোগ করবে না
r = reply("স্ট্রবেরি পুঁতির কিচেইন সম্পর্কে বিস্তারিত বলুন", "t7")
print("বিস্তারিত:", r)
check("স্ট্রবেরি" in r and "যোগ করলাম" not in r, "বিস্তারিত বললে তথ্য দেয়, কার্টে যোগ করে না")

# ৯. "এটার দাম কত?" — আগে প্রোডাক্ট বলা থাকলে সেটাই বোঝায়
s = "t8"
reply("স্ট্রবেরি কিচেইনটা কেমন?", s)
r = reply("etar dam koto?", s)
print("এটার দাম:", r)
check("স্ট্রবেরি" in r and "৳45" in r, "এটার দাম কত বললে আগের প্রোডাক্টের দাম দেয়")

# ১০. "এটার দাম কত?" — আগে কিছু না বলা থাকলে কোনটা জিজ্ঞেস করে
r = reply("etar dam koto?", "t9")
print("এটার দাম (প্রসঙ্গ ছাড়া):", r)
check("কোনটার" in r, "প্রসঙ্গ ছাড়া এটার দাম বললে কোনটা জিজ্ঞেস করে")

# ১১. যেকোনো প্রশ্ন — রোমান বাংলায় ফ্রি-ফর্ম প্রশ্নেও উত্তর দেবে (Gemini না থাকলে লিস্ট দেবে)
r = reply("delivery koto?", "t10")
print("ফ্রি-ফর্ম:", r)
check("৭০" in r and "১০০" in r, "ফ্রি-ফর্ম প্রশ্নেও প্রোডাক্ট/ডেলিভারি তথ্য দেয়")

# ১২. অ্যাডভান্সড বোঝাপড়া — অনেক রকম লেখা
adv = [
    ("delivery koto din lagbe?", "t11", "৭০"),
    ("Delivery charge koto?", "t12", "৭০"),
    ("payment kivabe korbo?", "t13", "bKash"),
    ("bkash number koto?", "t14", "01925921704"),
    ("minimum order koto pis?", "t15", "৪ পিস"),
    ("kivabe order korbo?", "t16", "স্ট্রবেরি"),
    ("dam koto?", "t17", "৪৫"),
    ("sob gulor dam koto?", "t18", "৪৫"),
    ("strawberry ta kemon dekhte?", "t19", "স্ট্রবেরি"),
    ("angur charm ta ki diye banano?", "t20", "আঙুর"),
    ("golapi ful ta kemon?", "t21", "গোলাপি"),
    ("What is the delivery charge?", "t22", "৭০"),
    ("How can I order?", "t23", "স্ট্রবেরি"),
    ("eta kemon?", "t24", "প্রোডাক্ট"),
    ("ful gula dekhaw", "t25", "গোলাপি"),
    ("whatsapp number koto?", "t26", "01925921704"),
    ("dhonnobad", "t27", "ধন্যবাদ"),
]
for msg, sid, expect in adv:
    r = reply(msg, sid)
    print(f"ADV [{msg}] -> {r[:120]}")
    check(expect in r, f"বোঝে: {msg}")

# ১৩. রোমান সংখ্যায় অর্ডার — "strawberry duita chai" কার্টে যোগ হয়
r = reply("strawberry duita chai", "t28")
print("রোমান সংখ্যা অর্ডার:", r)
check("স্ট্রবেরি" in r and "2" in r, "রোমান সংখ্যায় অর্ডার হয়")

# ১৪. আরও অ্যাডভান্সড — বানান ভুল, ক্রমিক, মোট হিসাব, একসাথে দুটো, কার্ট, স্ট্যাটাস
adv2 = [
    ("strobari tar dam koto?", "u1", "স্ট্রবেরি"),
    ("prothom tar dam koto?", "u2", "স্ট্রবেরি"),
    ("ditiyo ta kemon?", "u3", "আঙুর"),
    ("4ta strawberry nile koto hobe?", "u4", "180"),
    ("2ta strawberry ar 2ta angur nile mot koto?", "u5", "180"),
    ("tumi ke?", "u6", "Reading Bondhu"),
    ("kon ta valo?", "u7", "স্ট্রবেরি"),
    ("kemon acho?", "u8", "সহকারী"),
    ("strawberry na, angur chai", "u9", "আঙুর"),
]
for msg, sid, expect in adv2:
    r = reply(msg, sid)
    print(f"ADV2 [{msg}] -> {r[:140]}")
    check(expect in r, f"আরও অ্যাডভান্সড বোঝে: {msg}")

# এক মেসেজে দুটো প্রোডাক্ট অর্ডার
s = "u10"
r = reply("strawberry 2ta ar angur 2ta chai", s)
print("দুটো অর্ডার:", r)
check("স্ট্রবেরি" in r and "আঙুর" in r and "4 পিস" in r, "এক মেসেজে দুটো প্রোডাক্ট অর্ডার হয়")

# কার্ট দেখা
r = reply("cart e ki ache?", s)
print("কার্ট দেখা:", r)
check("আপনার কার্ট" in r and "স্ট্রবেরি" in r and "আঙুর" in r, "কার্ট দেখায়")

# "না" দিয়ে বাতিল — শুধু আঙুরই যোগ হবে, স্ট্রবেরি নয়
r = reply("strawberry na, angur chai", "u12")
print("না দিয়ে অর্ডার:", r)
check("আঙুর" in r and "স্ট্রবেরি" not in r.split("আপনার কার্ট")[0], "না বললে ওই প্রোডাক্ট যোগ হয় না")

# একটা বাদ দেওয়া
r = reply("angur ta bad dao", s)
print("বাদ দেওয়া:", r)
check("আঙুর" in r and "বাদ দিলাম" in r, "কার্ট থেকে একটা বাদ দেয়")

# অর্ডার স্ট্যাটাস — আগের অর্ডার RB-1001
r = reply("RB-1001 er status ki?", "u11")
print("স্ট্যাটাস:", r)
check("RB-1001" in r, "অর্ডার স্ট্যাটাস দেখায়")

print("\nসব টেস্ট পাস হয়েছে।")
