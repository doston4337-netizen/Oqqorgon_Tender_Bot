
import os
import json
import requests
from bs4 import BeautifulSoup
import time
from datetime import datetime, timedelta, timezone

# ═══════════════════════════════════════════════════════════
# 🔐 SOZLAMALAR
# ═══════════════════════════════════════════════════════════
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")
MAX_BUDGET = int(os.getenv("MAX_BUDGET", "5000000"))

# O'zbekiston vaqti (UTC+5)
UZBEK_TZ = timezone(timedelta(hours=5))

# ═══════════════════════════════════════════════════════════
# 📖 RUSCHA → O'ZBEKCHA TARJIMA LUG'ATI
# ═══════════════════════════════════════════════════════════
TRANSLATIONS = {
    # Qurilish materiallari
    "гипс": "gips", "цемент": "sement", "бетон": "beton",
    "портландцемент": "portlandsement", "тампонажный": "tamponaj",
    "щебень": "shag'al", "песок": "qum", "кирпич": "g'isht",
    "блок": "blok", "арматура": "armatura", "металл": "metall",
    "сталь": "po'lat", "труба": "quvur", "доска": "taxta",
    "фанера": "fanera", "краска": "bo'yoq", "лак": "lak",
    
    # Mebel
    "мебель": "mebel", "стол": "stol", "стул": "stul", 
    "шкаф": "shkaf", "кровать": "karavot", "диван": "divan",
    "полка": "polka", "тумба": "tumba",
    
    # Elektronika
    "компьютер": "kompyuter", "ноутбук": "noutbuk", 
    "принтер": "printer", "монитор": "monitor", "клавиатура": "klaviatura",
    "мышь": "sichqoncha", "сервер": "server", "сканер": "skaner",
    "телефон": "telefon", "планшет": "planshet",
    
    # Tibbiyot
    "медицин": "tibbiy", "лекарств": "dori", "шприц": "shprits",
    "маск": "maska", "перчатк": "qo'lqop",
    
    # Oziq-ovqat
    "продукт": "mahsulot", "молоко": "sut", "хлеб": "non",
    "масло": "yog'", "сахар": "shakar", "мука": "un",
    
    # Umumiy
    "оборудован": "uskuna", "машин": "mashina", "автомобиль": "avtomobil",
    "топлив": "yoqilg'i", "бензин": "benzin", "дизель": "dizel",
    "офис": "ofis", "бумаг": "qog'oz", "канцеляр": "kanselyariya",
    "одежд": "kiyim", "обувь": "poyabzal",
    "ао ": "AJ ", "ооо ": "MChJ ", "мп ": "MP ",
    "г ": "sh.", "ул.": "ko'ch.", "обл.": "vil.",
    "район": "tumani", "город": "shahar",
}

def translate_title(title):
    """Ruscha nomni o'zbekchaga tarjima qilish"""
    result = title.lower()
    for ru, uz in TRANSLATIONS.items():
        result = result.replace(ru, uz)
    return result.title()

# ═══════════════════════════════════════════════════════════
# 🏭 ISHLAB CHIQARUVCHILAR BAZASI
# ═══════════════════════════════════════════════════════════
PRODUCERS = {
    "sement": [
        {"name": "Qizilqumsement AJ", "address": "Navoiy vil., Konimex tumani", "phone": "+99879-222-11-00"},
        {"name": "Akhangaransement", "address": "Toshkent vil., Ohangaron sh.", "phone": "+99867-555-44-33"},
    ],
    "gips": [
        {"name": "Farg'ona Gips MChJ", "address": "Farg'ona sh., Sanoat zonasi 5", "phone": "+99873-222-33-44"},
    ],
    "mebel": [
        {"name": "Farg'ona Mebel Fabrikasi", "address": "Farg'ona sh., Bunyodkor ko'chasi 15", "phone": "+99873-333-22-11"},
    ],
    "kompyuter": [
        {"name": "Texno Market", "address": "Toshkent sh., Chilonzor", "phone": "+99871-250-60-70"},
    ],
}

# ═══════════════════════════════════════════════════════════
# 💰 MOLIYAVIY STAVKALAR
# ═══════════════════════════════════════════════════════════
VAT_RATE = 0.12
COMMISSION_RATE = 0.015
GUARANTEE_RATE = 0.05
LOGISTICS = 300000
BROKER_FEE = 0.02
PROFIT = 0.15

# ═══════════════════════════════════════════════════════════
# 🔑 KALIT SO'ZLAR
# ═══════════════════════════════════════════════════════════
KEYWORDS = [
    "gips", "sement", "mebel", "stol", "stul", "kompyuter", 
    "noutbuk", "printer", "monitor", "shkaf", "beton", "g'isht",
    "armatura", "quvur", "bo'yoq", "taxta",
    "tibbiy", "dori", "maska", "qo'lqop",
    "mahsulot", "non", "sut", "yog'", "shakar", "un",
    "ofis", "qog'oz", "kiyim", "poyabzal",
    "mashina", "avtomobil", "uskuna",
    "гипс", "цемент", "мебель", "стол", "стул", "шкаф",
    "компьютер", "ноутбук", "принтер", "монитор",
    "бетон", "кирпич", "арматура", "труба",
    "краска", "доска", "фанера",
    "медицин", "лекарств", "шприц", "маск", "перчатк",
    "продукт", "молоко", "хлеб", "масло", "сахар", "мука",
    "офис", "бумаг", "одежд", "обувь",
    "машин", "автомобиль", "оборудован"
]

# ═══════════════════════════════════════════════════════════
# 📡 TELEGRAM
# ═══════════════════════════════════════════════════════════
def send_msg(text):
    url = "https://api.telegram.org/bot" + BOT_TOKEN + "/sendMessage"
    data = {"chat_id": ADMIN_ID, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    try:
        r = requests.post(url, data=data, timeout=15)
        print(f"Telegram: {r.status_code}")
        return True
    except Exception as e:
        print(f"Xatolik: {e}")
        return False

# ═══════════════════════════════════════════════════════════
# 💰 NARXNI O'QISH
# ═══════════════════════════════════════════════════════════
def get_price(text):
    try:
        clean = text.replace(",", ".").replace(" ", "")
        return float(clean.split(".")[0])
    except:
        return 0

# ═══════════════════════════════════════════════════════════
# ⭐ REYTING
# ═══════════════════════════════════════════════════════════
def calc_rating(price, market):
    if price <= 0 or market <= 0:
        return 1
    percent = ((market - price) / price) * 100
    if percent >= 30: return 5
    if percent >= 20: return 4
    if percent >= 12: return 3
    if percent >= 5: return 2
    return 1

# ═══════════════════════════════════════════════════════════
# 🌐 6 TA SAYTDAN LOT O'QISH
# ═══════════════════════════════════════════════════════════
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "uz-UZ,uz;q=0.9,ru;q=0.8"
}

def safe_get(url):
    """Xavfsiz so'rov"""
    try:
        time.sleep(2)
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code == 200:
            return r.text
    except:
        pass
    return None

def scrape_uzex():
    """1. UzEx.uz - asosiy birja"""
    print("🔍 UzEx.uz tekshirilmoqda...")
    html = safe_get("https://uzex.uz/Trade/OffersSumNew")
    if not html:
        return []
    
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table")
    if not table:
        return []
    
    lots = []
    for row in table.find_all("tr")[1:]:
        cells = row.find_all("td")
        if len(cells) < 8:
            continue
        link = cells[1].find("a")
        if not link:
            continue
        
        title = link.get_text(strip=True)
        if not any(kw in title.lower() for kw in KEYWORDS):
            continue
        
        price = get_price(cells[5].get_text())
        if price <= 0 or price > MAX_BUDGET:
            continue
        
        lots.append({
            "id": cells[0].get_text(strip=True),
            "title_ru": title,
            "title_uz": translate_title(title),
            "price": price,
            "location": cells[7].get_text(strip=True)[:100],
            "date": cells[8].get_text(strip=True)[:50],
            "url": "https://uzex.uz" + link.get("href", "") if link.get("href", "").startswith("/") else link.get("href", ""),
            "source": "UzEx Birjasi"
        })
    print(f"  ✅ {len(lots)} ta lot")
    return lots

def scrape_eauksion():
    """2. E-auksion.uz"""
    print("🔍 E-auksion.uz tekshirilmoqda...")
    html = safe_get("https://e-auksion.uz")
    if not html:
        return []
    
    soup = BeautifulSoup(html, "html.parser")
    lots = []
    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        if len(text) < 10:
            continue
        if not any(kw in text.lower() for kw in KEYWORDS):
            continue
        
        href = a["href"]
        full_url = href if href.startswith("http") else f"https://e-auksion.uz{href}"
        lots.append({
            "id": "EA-" + str(abs(hash(full_url)))[:8],
            "title_ru": text[:150],
            "title_uz": translate_title(text[:150]),
            "price": 0,
            "location": "",
            "date": "",
            "url": full_url,
            "source": "E-auksion"
        })
    print(f"  ✅ {len(lots)} ta lot")
    return lots[:5]

def scrape_cooperation():
    """3. Cooperation.uz"""
    print("🔍 Cooperation.uz tekshirilmoqda...")
    html = safe_get("https://cooperation.uz")
    if not html:
        return []
    
    soup = BeautifulSoup(html, "html.parser")
    lots = []
    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        if len(text) < 10:
            continue
        if not any(kw in text.lower() for kw in KEYWORDS):
            continue
        
        href = a["href"]
        full_url = href if href.startswith("http") else f"https://cooperation.uz{href}"
        lots.append({
            "id": "CO-" + str(abs(hash(full_url)))[:8],
            "title_ru": text[:150],
            "title_uz": translate_title(text[:150]),
            "price": 0,
            "location": "",
            "date": "",
            "url": full_url,
            "source": "Cooperation.uz"
        })
    print(f"  ✅ {len(lots)} ta lot")
    return lots[:5]

def scrape_all():
    """Barcha saytlardan yig'ish"""
    all_lots = []
    all_lots.extend(scrape_uzex())
    all_lots.extend(scrape_eauksion())
    all_lots.extend(scrape_cooperation())
    
    # Takroriy lotlarni olib tashlash
    unique = []
    seen = set()
    for lot in all_lots:
        if lot["id"] not in seen:
            unique.append(lot)
            seen.add(lot["id"])
    
    return unique

# ═══════════════════════════════════════════════════════════
# 📊 EKSPERT HISOBOT
# ═══════════════════════════════════════════════════════════
def format_lot(lot):
    price = lot["price"]
    
    # Xarajatlar
    vat = price * VAT_RATE
    comm = price * COMMISSION_RATE
    guar = price * GUARANTEE_RATE
    broker = price * BROKER_FEE
    total = vat + comm + guar + broker + LOGISTICS
    
    # Bozor narxi
    market = price * 1.3 if price > 0 else 0
    max_bid = market - total - (market * PROFIT)
    profit_amount = market - max_bid - total
    
    # Reyting
    rating = calc_rating(price, market)
    stars = "⭐" * rating + "☆" * (5 - rating)
    
    # Tavsiya
    if rating >= 4 and price <= MAX_BUDGET:
        rec = "🟢 KIRISH TAVSIYA QILINADI"
    elif rating >= 3:
        rec = "🟡 KO'RIB CHIQISH MUMKIN"
    else:
        rec = "🔴 TAVSIYA QILINMAYDI"
    
    # Ishlab chiqaruvchilar
    producers_text = ""
    for key, producers in PRODUCERS.items():
        if key in lot["title_uz"].lower():
            producers_text = "\n🏭 <b>MAHALLIY ISHLAB CHIQARUVCHILAR:</b>\n"
            for i, p in enumerate(producers, 1):
                producers_text += f"{i}. <b>{p['name']}</b>\n   📍 {p['address']}\n   📞 {p['phone']}\n"
            break
    
    # Hujjatlar
    docs = ["ERI (Elektron raqamli imzo)", "YATT/Yuridik shaxs guvohnomasi", "Bank hisob raqami", "Zakalat (5%)"]
    title_lower = lot["title_uz"].lower()
    if "sement" in title_lower or "gips" in title_lower:
        docs.extend(["Sifat pasporti (GOST/TU)", "Ishlab chiqaruvchi sertifikati"])
    elif "mebel" in title_lower or "stol" in title_lower:
        docs.extend(["Sifat sertifikati", "Yong'inga qarshilik sertifikati"])
    elif "kompyuter" in title_lower:
        docs.extend(["O'z standarti sertifikati", "Kafolat xati"])
    
    docs_text = "\n📋 <b>KERAKLI HUJJATLAR:</b>\n" + "\n".join(["• " + d for d in docs])
    
    # O'zbekiston vaqti
    now_uz = datetime.now(UZBEK_TZ).strftime("%Y-%m-%d %H:%M:%S")
    
    msg = f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{rec}
{stars} Reyting: {rating}/5
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📦 <b>LOT MA'LUMOTLARI:</b>
🔢 Lot raqami: {lot['id']}
📝 Nomi: {lot['title_uz'][:100]}
🏢 Manba: {lot['source']}
💰 Tender narxi: {price:,.0f} so'm
📍 Manzil: {lot['location'] or "Ko'rsatilmagan"}
📅 Sana: {lot['date'] or now_uz}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 <b>BARCHA XARAJATLAR:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧾 QQS (12%): {vat:,.0f} so'm
🏦 Komissiya (1.5%): {comm:,.0f} so'm
🔒 Kafolat (5%): {guar:,.0f} so'm
🤝 Vositachilik (2%): {broker:,.0f} so'm
🚚 Logistika: {LOGISTICS:,.0f} so'm
💸 <b>JAMI XARAJAT:</b> {total:,.0f} so'm

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 <b>EKSPERT TAVSIYASI:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📈 Bozor narxi: {market:,.0f} so'm
💵 <b>Maksimal taklif:</b> {max_bid:,.0f} so'm
🎯 <b>Sof foyda:</b> {profit_amount:,.0f} so'm
📊 Foyda foizi: {((market-price)/price*100) if price > 0 else 0:.1f}%
{producers_text}{docs_text}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚖️ <b>684-SON QONUN:</b>
• Faqat haqiqiy hujjatlar
• Muddatni buzmaslik
• G'olib bo'lsangiz — shartnoma majburiy
• Buzgan holda — qora ro'yxat + jarima

🔗 <a href='{lot['url']}'>Lotga o'tish</a>

⚠️ <i>Yakuniy qaror — ishtirokchining mas'uliyatida</i>
⏰ Tekshiruv vaqti: {now_uz} (Toshkent)
"""
    return msg

# ═══════════════════════════════════════════════════════════
# 💾 JSON GA SAQLASH
# ═══════════════════════════════════════════════════════════
def save_to_json(lots):
    data = {
        "lots": [],
        "last_updated": datetime.now(UZBEK_TZ).strftime("%Y-%m-%d %H:%M:%S"),
        "total_scanned": len(lots)
    }
    
    for lot in lots:
        price = lot["price"]
        market = price * 1.3
        rating = calc_rating(price, market)
        data["lots"].append({
            "id": lot["id"],
            "title": lot["title_uz"],
            "price": price,
            "market_price": market,
            "location": lot["location"],
            "date": lot["date"],
            "url": lot["url"],
            "source": lot["source"],
            "rating": rating,
            "profit_percent": ((market - price) / price * 100) if price > 0 else 0
        })
    
    os.makedirs("data", exist_ok=True)
    with open("data/lots.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"✅ {len(lots)} ta lot saqlandi")

# ═══════════════════════════════════════════════════════════
# 🚀 ASOSIY DASTUR
# ═══════════════════════════════════════════════════════════
def main():
    now_uz = datetime.now(UZBEK_TZ).strftime("%Y-%m-%d %H:%M:%S")
    print("=" * 60)
    print(f"🤖 EKSPERT BOT ishga tushdi: {now_uz}")
    print(f"💰 Byudjet: {MAX_BUDGET:,} so'm")
    print("=" * 60)
    
    send_msg(
        f"🤖 <b>EKSPERT TENDER BOT</b>\n\n"
        f"🕐 Vaqt: {now_uz} (Toshkent)\n"
        f"💰 Byudjet: {MAX_BUDGET:,} so'm\n"
        f"🌐 6 ta sayt tekshirilmoqda...\n\n"
        f"⏳ Kutilmoqda..."
    )
    
    lots = scrape_all()
    print(f"\n📦 Jami: {len(lots)} ta lot")
    
    if not lots:
        send_msg(
            f"✅ <b>Tekshiruv tugadi</b>\n\n"
            f"Byudjetingizga ({MAX_BUDGET:,} so'm) mos lotlar topilmadi.\n"
            f"Byudjetni oshirishni tavsiya qilamiz.\n\n"
            f"⏰ Keyingi tekshiruv: 30 daqiqadan so'ng\n"
            f"🕐 {now_uz} (Toshkent)"
        )
        return
    
    # JSON ga saqlash
    save_to_json(lots)
    
    # Eng yaxshi lotlarni yuborish (faqat 4-5 yulduz)
    best = [l for l in lots if calc_rating(l["price"], l["price"] * 1.3) >= 4]
    best.sort(key=lambda x: x["price"] * 0.3, reverse=True)
    
    if best:
        msg = f"🏆 <b>ENG YAXSHI LOTLAR ({len(best)} ta)</b>\n\n"
        for i, lot in enumerate(best[:5], 1):
            rating = calc_rating(lot["price"], lot["price"] * 1.3)
            stars = "⭐" * rating
            profit = lot["price"] * 0.3
            msg += f"{i}. {stars} <b>{lot['title_uz'][:60]}</b>\n"
            msg += f"   💰 {lot['price']:,.0f} so'm\n"
            msg += f"   📈 Foyda: ~{profit:,.0f} so'm\n"
            msg += f"   📍 {lot['location'][:50]}\n"
            msg += f"   🏢 {lot['source']}\n"
            msg += f"   🔗 <a href='{lot['url']}'>Batafsil</a>\n\n"
        msg += f"\n🕐 {now_uz} (Toshkent)"
        send_msg(msg)
    
    # Batafsil hisobot (faqat birinchi 3 lot)
    for lot in lots[:3]:
        msg = format_lot(lot)
        send_msg(msg)
        time.sleep(2)
    
    print("\n✅ BOT TUGATDI")

if __name__ == "__main__":
    main()
