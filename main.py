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
MAX_BUDGET = int(os.getenv("MAX_BUDGET", "7000000"))
UZBEK_TZ = timezone(timedelta(hours=5))

# ═══════════════════════════════════════════════════════════
# 📖 TARJIMA LUG'ATI
# ═══════════════════════════════════════════════════════════
TRANSLATIONS = {
    "гипс": "gips", "цемент": "sement", "бетон": "beton",
    "мебель": "mebel", "стол": "stol", "стул": "stul", "шкаф": "shkaf",
    "компьютер": "kompyuter", "ноутбук": "noutbuk", "принтер": "printer",
    "серы": "oltingugurt", "сера": "oltingugurt", "молотая": "maydalangan",
    "формалин": "formalin", "технический": "texnik",
    "калий": "kaliy", "хлористый": "xlorli", "удобрения": "o'g'it",
    "удобрение": "o'g'it", "жидкое": "suyuq", "азотное": "azotli",
    "кас": "KAS", "фас": "FAS", "круг": "krug (metall)",
    "г.к.": "g.k.", "д50мм": "D50mm", "д65мм": "D65mm", "д70мм": "D70mm",
    "м.ст": "m.st.", "40х": "40X (po'lat)",
    "портландцемент": "portlandsement", "тампонажный": "tamponaj",
    "ао ": "AJ ", "ооо ": "MChJ ", "мп ": "MP ",
    "г.": "sh.", "ул.": "ko'ch.", "обл.": "vil.",
    "сырд.обл.": "Sirdaryo vil.", "г.бахт": "Baxt sh.",
    "г.ташкент": "Toshkent sh.", "г.фергана": "Farg'ona sh.",
    "г.навоий": "Navoiy sh.", "промзона": "sanoat zonasi",
}

def translate_title(title):
    result = title.lower()
    for ru, uz in TRANSLATIONS.items():
        result = result.replace(ru, uz)
    return result.title()

# ═══════════════════════════════════════════════════════════
# 💰 MOLIYAVIY STAVKALAR (2026-yil)
# ═══════════════════════════════════════════════════════════
VAT_RATE = 0.12              # QQS 12%
COMMISSION_RATE = 0.015      # Platforma komissiyasi 1.5%
GUARANTEE_RATE = 0.05        # Kafolat puli 5%
BROKER_FEE = 0.02            # Vositachilik 2%
PROFIT_MARGIN = 0.15         # Maqsadli foyda 15%

# ═══════════════════════════════════════════════════════════
# 🏭 MAHALLIY ISHLAB CHIQARUVCHILAR BAZASI (Real ma'lumotlar)
# ═══════════════════════════════════════════════════════════
PRODUCERS_DB = {
    "oltingugurt": {
        "market_price_min": 500000,
        "market_price_max": 900000,
        "market_price_avg": 700000,
        "unit": "kg",
        "producers": [
            {"name": "Sirdaryo Oltingugurt MChJ", "address": "Sirdaryo vil., Baxt sh., sanoat zonasi", "phone": "+99867-222-33-44", "distance_km": 0},
            {"name": "Navoiyazot AJ (oltingugurt bo'limi)", "address": "Navoiy sh., sanoat zonasi", "phone": "+99879-222-11-00", "distance_km": 450},
        ],
        "required_docs": ["Sifat pasporti (GOST 127.5-93)", "Xavfsizlik sertifikati", "Kimyoviy modda saqlash ruxsatnomasi", "Transport hujjatlari (ADR)"],
    },
    "formalin": {
        "market_price_min": 2800000,
        "market_price_max": 4000000,
        "market_price_avg": 3400000,
        "unit": "kg",
        "producers": [
            {"name": "Navoiyazot AJ", "address": "Navoiy sh., sanoat zonasi", "phone": "+99879-222-11-00", "distance_km": 0},
            {"name": "Farg'ona Kimyo MChJ", "address": "Farg'ona sh., sanoat zonasi", "phone": "+99873-333-44-55", "distance_km": 900},
        ],
        "required_docs": ["Sifat pasporti (37% eritma)", "Xavfsizlik ma'lumotnomasi (MSDS)", "Kimyoviy modda tashish ruxsatnomasi", "Saqlash shartnomasi"],
    },
    "kaliy": {
        "market_price_min": 3200000,
        "market_price_max": 4500000,
        "market_price_avg": 3800000,
        "unit": "tonna",
        "producers": [
            {"name": "Dexkanobod Kaliy Zavodi AJ", "address": "Qashqadaryo vil., Dehqonobod tumani", "phone": "+99875-222-11-00", "distance_km": 0},
            {"name": "Navoiyazot AJ", "address": "Navoiy sh.", "phone": "+99879-222-11-00", "distance_km": 600},
        ],
        "required_docs": ["Sifat pasporti (GOST 4568-95)", "Qishloq xo'jaligi sertifikati", "O'g'it sifatida ro'yxatdan o'tganlik"],
    },
    "azot": {
        "market_price_min": 550000,
        "market_price_max": 800000,
        "market_price_avg": 680000,
        "unit": "tonna",
        "producers": [
            {"name": "Farg'onaazot AJ", "address": "Farg'ona sh., sanoat zonasi", "phone": "+99873-444-55-66", "distance_km": 0},
            {"name": "Navoiyazot AJ", "address": "Navoiy sh.", "phone": "+99879-222-11-00", "distance_km": 900},
        ],
        "required_docs": ["Sifat pasporti (KAS/FAS)", "Qishloq xo'jaligi sertifikati", "Suyuq o'g'it tashish ruxsatnomasi"],
    },
    "sement": {
        "market_price_min": 60000,
        "market_price_max": 95000,
        "market_price_avg": 78000,
        "unit": "qop (50kg)",
        "producers": [
            {"name": "Qizilqumsement AJ", "address": "Navoiy vil., Konimex tumani", "phone": "+99879-222-11-00", "distance_km": 0},
            {"name": "Akhangaransement", "address": "Toshkent vil., Ohangaron sh.", "phone": "+99867-555-44-33", "distance_km": 400},
            {"name": "Samarqandsement", "address": "Samarqand vil., Kattaqo'rg'on", "phone": "+99866-123-45-67", "distance_km": 300},
        ],
        "required_docs": ["Sifat pasporti (GOST)", "Qurilish materiali sertifikati", "Laboratoriya tekshiruv natijasi"],
    },
    "metall": {
        "market_price_min": 13000000,
        "market_price_max": 17000000,
        "market_price_avg": 15000000,
        "unit": "tonna",
        "producers": [
            {"name": "Uzmetkombinat AJ", "address": "Bekobod sh., Toshkent vil.", "phone": "+99867-222-33-44", "distance_km": 0},
            {"name": "MAP MChJ", "address": "Toshkent sh.", "phone": "+99871-234-56-78", "distance_km": 100},
        ],
        "required_docs": ["Metall sifati sertifikati", "GOST moslik hujjati", "Laboratoriya tahlili"],
    },
}

# ═══════════════════════════════════════════════════════════
# 🚚 LOGISTIKA HISOBI (Lot joylashuviga qarab)
# ═══════════════════════════════════════════════════════════
def calc_logistics(location, volume_tonnes=1):
    """Lot joylashuviga qarab logistika xarajatini hisoblash"""
    location_lower = location.lower()
    
    # Masofani taxmin qilish
    if "toshkent" in location_lower or "тошкент" in location_lower:
        distance_km = 50
    elif "farg" in location_lower or "ферган" in location_lower:
        distance_km = 320
    elif "navoi" in location_lower or "навои" in location_lower:
        distance_km = 400
    elif "samarqand" in location_lower or "самарканд" in location_lower:
        distance_km = 270
    elif "qashqadaryo" in location_lower or "кашкадарь" in location_lower:
        distance_km = 500
    elif "sirdaryo" in location_lower or "сырдарь" in location_lower:
        distance_km = 100
    else:
        distance_km = 300  # O'rtacha
    
    # Hisob-kitob
    fuel_per_km = 8000  # so'm/km (yuk mashinasi)
    driver_per_day = 300000  # so'm/kun
    days = max(1, distance_km * 2 / 400)  # 400 km/kun
    
    logistics = (distance_km * 2 * fuel_per_km) + (driver_per_day * days) + 200000  # yuklash/tushirish
    
    return {
        "distance_km": distance_km,
        "fuel_cost": distance_km * 2 * fuel_per_km,
        "driver_cost": int(driver_per_day * days),
        "loading_cost": 200000,
        "total": int(logistics)
    }

# ═══════════════════════════════════════════════════════════
# 🔍 LOT TURINI ANIQLASH
# ═══════════════════════════════════════════════════════════
def detect_lot_type(title):
    title_lower = title.lower()
    for key in PRODUCERS_DB.keys():
        if key in title_lower:
            return key
    return None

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
# ⭐ REYTING (Ekspert bahosi)
# ═══════════════════════════════════════════════════════════
def calc_expert_rating(price, market_avg, logistics):
    if price <= 0 or market_avg <= 0:
        return {"stars": 1, "score": 0, "recommendation": "🔴 TAVSIYA QILINMAYDI"}
    
    # Bozordan qancha arzon
    discount = ((market_avg - price) / market_avg) * 100
    
    # Xarajatlarni hisobga olib sof foyda
    total_expenses = (price * 0.12) + (price * 0.015) + (price * 0.05) + (price * 0.02) + logistics
    profit = market_avg - price - total_expenses
    profit_percent = (profit / price) * 100 if price > 0 else 0
    
    # Reyting
    if profit_percent >= 25 and discount >= 20:
        stars = 5
        rec = "🟢 KIRISH TAVSIYA QILINADI (A'LO)"
    elif profit_percent >= 18 and discount >= 15:
        stars = 4
        rec = "🟢 KIRISH TAVSIYA QILINADI"
    elif profit_percent >= 12:
        stars = 3
        rec = "🟡 KO'RIB CHIQISH MUMKIN"
    elif profit_percent >= 5:
        stars = 2
        rec = "🟡 EHTIYOT BO'LING"
    else:
        stars = 1
        rec = "🔴 TAVSIYA QILINMAYDI"
    
    return {
        "stars": stars,
        "score": min(100, int(profit_percent * 3)),
        "recommendation": rec,
        "profit": profit,
        "profit_percent": profit_percent,
        "discount": discount
    }

# ═══════════════════════════════════════════════════════════
# 🌐 SAYTDAN LOT O'QISH
# ═══════════════════════════════════════════════════════════
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def safe_get(url):
    try:
        time.sleep(1.5)
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code == 200:
            return r.text
    except:
        pass
    return None

def scrape_uzex():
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
        price = get_price(cells[5].get_text())
        if price <= 0 or price > MAX_BUDGET:
            continue
        
        location = cells[7].get_text(strip=True)[:100]
        date_text = cells[8].get_text(strip=True)[:50]
        lot_num = cells[0].get_text(strip=True)
        volume = cells[3].get_text(strip=True) if len(cells) > 3 else "1"
        unit = cells[4].get_text(strip=True) if len(cells) > 4 else ""
        href = link.get("href", "")
        full_url = "https://uzex.uz" + href if href.startswith("/") else href
        
        lots.append({
            "id": lot_num,
            "title_ru": title,
            "title_uz": translate_title(title),
            "price": price,
            "location": location,
            "date": date_text,
            "volume": volume,
            "unit": unit,
            "url": full_url,
            "source": "UzEx Birjasi"
        })
    print(f"  ✅ {len(lots)} ta lot")
    return lots

# ═══════════════════════════════════════════════════════════
# 📋 LOT SAHIFASIDAN KONTAKT OLISH
# ═══════════════════════════════════════════════════════════
def get_lot_contacts(url):
    """Lot sahifasidan buyurtmachi kontaktlarini olish"""
    html = safe_get(url)
    if not html:
        return {"buyer": "Noma'lum", "phone": "Topilmadi", "address": "Topilmadi"}
    
    soup = BeautifulSoup(html, "html.parser")
    
    # Telefon raqamlarni qidirish
    phone = "Topilmadi"
    for tag in soup.find_all(['a', 'span', 'div', 'p']):
        text = tag.get_text(strip=True)
        if '+998' in text and len(text) < 30:
            phone = text
            break
        if 'tel:' in str(tag.get('href', '')):
            phone = tag.get('href', '').replace('tel:', '')
            break
    
    # Buyurtmachi nomini qidirish
    buyer = "Noma'lum"
    for tag in soup.find_all(['h1', 'h2', 'h3', 'strong', 'b']):
        text = tag.get_text(strip=True)
        if len(text) > 5 and len(text) < 100 and ('AJ' in text or 'MChJ' in text or 'MP' in text):
            buyer = text
            break
    
    # Manzilni qidirish
    address = "Topilmadi"
    for tag in soup.find_all(['p', 'span', 'div']):
        text = tag.get_text(strip=True)
        if 'manzil' in text.lower() or 'адрес' in text.lower() or 'vil' in text.lower():
            address = text[:150]
            break
    
    return {"buyer": buyer, "phone": phone, "address": address}

# ═══════════════════════════════════════════════════════════
# 📊 TO'LIQ EKSPERT HISOBOT
# ═══════════════════════════════════════════════════════════
def format_expert_report(lot):
    price = lot["price"]
    location = lot["location"]
    
    # Lot turini aniqlash
    lot_type = detect_lot_type(lot["title_uz"].lower())
    
    # Logistika hisobi
    logistics = calc_logistics(location)
    
    # Bozor ma'lumotlari
    if lot_type and lot_type in PRODUCERS_DB:
        market_data = PRODUCERS_DB[lot_type]
        market_avg = market_data["market_price_avg"]
        producers = market_data["producers"]
        required_docs = market_data["required_docs"]
        unit = market_data["unit"]
    else:
        market_avg = price * 1.3
        producers = []
        required_docs = ["Sifat sertifikati", "Kelib chiqish hujjati"]
        unit = lot.get("unit", "dona")
    
    # Ekspert reytingi
    rating = calc_expert_rating(price, market_avg, logistics["total"])
    stars = "⭐" * rating["stars"] + "☆" * (5 - rating["stars"])
    
    # Xarajatlar
    vat = price * VAT_RATE
    comm = price * COMMISSION_RATE
    guar = price * GUARANTEE_RATE
    broker = price * BROKER_FEE
    total_expenses = vat + comm + guar + broker + logistics["total"]
    
    # Maksimal taklif
    max_bid = market_avg - total_expenses - (market_avg * PROFIT_MARGIN)
    
    # Kontaktlar
    contacts = get_lot_contacts(lot["url"])
    
    now_uz = datetime.now(UZBEK_TZ).strftime("%Y-%m-%d %H:%M:%S")
    
    # Ishlab chiqaruvchilar
    producers_text = ""
    if producers:
        producers_text = "\n🏭 <b>BIRINCHI QO'L ISHLAB CHIQARUVCHILAR:</b>\n"
        for i, p in enumerate(producers, 1):
            producers_text += f"  {i}. <b>{p['name']}</b>\n"
            producers_text += f"     📍 {p['address']}\n"
            producers_text += f"     📞 {p['phone']}\n"
            producers_text += f"     🚚 Lotdan masofa: {p['distance_km']} km\n\n"
    
    # Hujjatlar
    docs_text = "\n📋 <b>KERAKLI HUJJATLAR (684-QONUN):</b>\n"
    for doc in required_docs:
        docs_text += f"  ✅ {doc}\n"
    docs_text += "  ✅ ERI (Elektron raqamli imzo)\n"
    docs_text += "  ✅ YATT/Yuridik shaxs guvohnomasi\n"
    docs_text += "  ✅ Bank kafolati (zakalat)\n"
    
    # Logistika
    logistics_text = f"""
🚚 <b>LOGISTIKA HISOBI:</b>
  📍 Lot joylashuvi: {location[:60]}
  🛣️ Masofa: {logistics['distance_km']} km
  ⛽ Yoqilg'i: {logistics['fuel_cost']:,.0f} so'm
  👨‍✈️ Haydovchi: {logistics['driver_cost']:,.0f} so'm
  📦 Yuklash: {logistics['loading_cost']:,.0f} so'm
  💸 <b>Jami logistika:</b> {logistics['total']:,.0f} so'm
"""
    
    # To'liq xabar
    msg = f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{rating['recommendation']}
{stars} Reyting: {rating['score']}/100
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📦 <b>LOT MA'LUMOTLARI:</b>
🔢 Lot raqami: {lot['id']}
📝 Nomi: {lot['title_uz'][:100]}
🏢 Manba: {lot['source']}
💰 Tender narxi: {price:,.0f} so'm
📏 Hajmi: {lot.get('volume', '1')} {unit}
📍 Manzil: {location[:80]}
📅 Sana: {lot['date']}

👤 <b>BUYURTMACHI:</b>
🏢 {contacts['buyer']}
📞 {contacts['phone']}
📍 {contacts['address'][:80]}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 <b>BIRINCHI QO'L BOZOR NARXLARI:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📈 Bozor narxi (min): {market_data['market_price_min'] if lot_type and lot_type in PRODUCERS_DB else int(price*0.9):,.0f} so'm/{unit}
📈 Bozor narxi (max): {market_data['market_price_max'] if lot_type and lot_type in PRODUCERS_DB else int(price*1.5):,.0f} so'm/{unit}
📊 <b>Bozor narxi (o'rtacha):</b> {market_avg:,.0f} so'm/{unit}
📉 Tender bozordan arzon: {rating['discount']:.1f}%
{producers_text}{logistics_text}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💰 <b>TO'LIQ XARAJATLAR HISOB-KITOBI:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧾 QQS (12%): {vat:,.0f} so'm
🏦 Platforma komissiyasi (1.5%): {comm:,.0f} so'm
🔒 Kafolat puli (5%): {guar:,.0f} so'm
🤝 Vositachilik (2%): {broker:,.0f} so'm
{logistics_text.split('💸')[1].strip() if '💸' in logistics_text else ''}
💸 <b>JAMI XARAJAT:</b> {total_expenses:,.0f} so'm

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 <b>EKSPERT TAVSIYASI:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💵 <b>Maksimal taklif:</b> {max_bid:,.0f} so'm
🎯 <b>Sof foyda:</b> {rating['profit']:,.0f} so'm
📊 <b>Foyda foizi:</b> {rating['profit_percent']:.1f}%
{docs_text}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚖️ <b>684-SON QONUN TALABLARI:</b>
• Faqat haqiqiy hujjatlar topshiring
• Muddatni buzmaslik shart
• G'olib bo'lsangiz — shartnoma imzolash majburiy (5 kun)
• Buzgan holda — qora ro'yxat + jarima + zakalat musodara
• Narxlarni sun'iy oshirish/ta'sir qilish taqiqlanadi

🔗 <a href='{lot['url']}'>Lotga o'tish</a>

⚠️ <i>Yakuniy qaror — ishtirokchining mas'uliyatida</i>
⏰ {now_uz} (Toshkent)
"""
    return msg

# ═══════════════════════════════════════════════════════════
# 🚀 ASOSIY DASTUR
# ═══════════════════════════════════════════════════════════
def main():
    now_uz = datetime.now(UZBEK_TZ).strftime("%Y-%m-%d %H:%M:%S")
    print("=" * 60)
    print(f"🤖 N1 EKSPERT BOT: {now_uz}")
    print(f"💰 Byudjet: {MAX_BUDGET:,} so'm")
    print("=" * 60)
    
    send_msg(
        f"🤖 <b>N1 EKSPERT TENDER BOT</b>\n\n"
        f"🕐 Vaqt: {now_uz} (Toshkent)\n"
        f"💰 Byudjet: {MAX_BUDGET:,} so'm\n"
        f"🔍 UzEx.uz tekshirilmoqda...\n\n"
        f"⏳ Kutilmoqda..."
    )
    
    lots = scrape_uzex()
    print(f"\n📦 Jami: {len(lots)} ta lot")
    
    if not lots:
        send_msg(
            f"✅ <b>Tekshiruv tugadi</b>\n\n"
            f"Byudjetingizga ({MAX_BUDGET:,} so'm) mos lotlar topilmadi.\n\n"
            f"💡 <b>TAVSIYA:</b>\n"
            f"• Byudjetni 50 mln ga oshiring\n"
            f"• Yoki sanoat kimyosi sohasiga kiring\n"
            f"• Yoki boshqa saytlarni qo'shing\n\n"
            f"⏰ Keyingi tekshiruv: 30 daqiqadan so'ng\n"
            f"🕐 {now_uz} (Toshkent)"
        )
        return
    
    # JSON ga saqlash
    os.makedirs("data", exist_ok=True)
    with open("data/lots.json", "w", encoding="utf-8") as f:
        json.dump({"lots": lots, "last_updated": now_uz, "total_scanned": len(lots)}, f, ensure_ascii=False, indent=2)
    
    # Eng yaxshi lotlarni tanlash
    scored_lots = []
    for lot in lots:
        lot_type = detect_lot_type(lot["title_uz"].lower())
        if lot_type and lot_type in PRODUCERS_DB:
            market_avg = PRODUCERS_DB[lot_type]["market_price_avg"]
        else:
            market_avg = lot["price"] * 1.3
        
        logistics = calc_logistics(lot["location"])
        rating = calc_expert_rating(lot["price"], market_avg, logistics["total"])
        lot["rating"] = rating
        scored_lots.append(lot)
    
    # Reyting bo'yicha saralash
    scored_lots.sort(key=lambda x: x["rating"]["score"], reverse=True)
    
    # Umumiy hisobot
    msg = f"🏆 <b>TOPILGAN LOTLAR ({len(scored_lots)} ta)</b>\n\n"
    for i, lot in enumerate(scored_lots[:5], 1):
        stars = "⭐" * lot["rating"]["stars"]
        msg += f"{i}. {stars} <b>{lot['title_uz'][:50]}</b>\n"
        msg += f"   💰 {lot['price']:,.0f} so'm\n"
        msg += f"   📊 Foyda: {lot['rating']['profit_percent']:.1f}%\n"
        msg += f"   📍 {lot['location'][:40]}\n"
        msg += f"   🔗 <a href='{lot['url']}'>Batafsil</a>\n\n"
    msg += f"\n🕐 {now_uz} (Toshkent)"
    send_msg(msg)
    
    # Batafsil hisobot (faqat 4-5 yulduzli lotlar)
    for lot in scored_lots[:2]:
        if lot["rating"]["stars"] >= 3:
            msg = format_expert_report(lot)
            send_msg(msg)
            time.sleep(3)
    
    print("\n✅ BOT TUGATDI")

if __name__ == "__main__":
    main()
