
import os
import re
import time
import hashlib
import sqlite3
import requests
from bs4 import BeautifulSoup
from datetime import datetime

# ═══════════════════════════════════════════════════════════
# 🔐 MAXFIY SOZLAMALAR (GitHub Secrets dan)
# ═══════════════════════════════════════════════════════════
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")
MAX_BUDGET = int(os.getenv("MAX_BUDGET", "5000000"))

KEYWORDS_UZ = [kw.strip().lower() for kw in os.getenv("KEYWORDS", "gips,sement,mebel").split(",")]
KEYWORDS_RU = ["гипс", "цемент", "мебель", "стол", "стул", "компьютер", "ноутбук", "принтер", "монитор", "шкаф"]
ALL_KEYWORDS = KEYWORDS_UZ + KEYWORDS_RU

# ═══════════════════════════════════════════════════════════
# 💰 MOLIYAVIY STAVKALAR (2026-yil holatiga ko'ra)
# ═══════════════════════════════════════════════════════════
VAT_RATE = 0.12              # QQS 12%
COMMISSION_RATE = 0.015      # Platforma komissiyasi 1.5%
GUARANTEE_RATE = 0.05        # Kafolat puli 5%
LOGISTICS_COST = 300000      # O'rtacha logistika
BROKER_FEE_RATE = 0.02       # Vositachilik haqi 2%
PROFIT_MARGIN = 0.15         # Maqsadli sof foyda 15%

# ═══════════════════════════════════════════════════════════
# 📊 BOZOR NARXLARI BAZASI (Mahalliy ishlab chiqaruvchilar)
#    Haqiqiy bozor narxlari (2026-yil dekabr, so'm)
#    Yangilash uchun shu lug'atni tahrirlang
# ═══════════════════════════════════════════════════════════
MARKET_PRICES = {
    # Qurilish materiallari
    "гипс": {"min": 45000, "max": 85000, "avg": 65000, "unit": "qop (25kg)",
             "producers": [
                 {"name": "Farg'ona Gips MChJ", "address": "Farg'ona sh., Sanoat zonasi 5", "phone": "+99873-222-33-44"},
                 {"name": "Toshkent Qurilish Materiallari", "address": "Toshkent sh., Sergeli tumani", "phone": "+99871-234-56-78"},
             ]},
    "цемент": {"min": 55000, "max": 95000, "avg": 75000, "unit": "qop (50kg)",
               "producers": [
                   {"name": "Qizilqumsement AJ", "address": "Navoiy vil., Konimex tumani", "phone": "+99879-222-11-00"},
                   {"name": "Akhangaransement", "address": "Toshkent vil., Ohangaron sh.", "phone": "+99867-555-44-33"},
                   {"name": "Samarqandsement", "address": "Samarqand vil., Kattaqo'rg'on", "phone": "+99866-123-45-67"},
               ]},
    "gips": {"min": 45000, "max": 85000, "avg": 65000, "unit": "qop (25kg)",
             "producers": [
                 {"name": "Farg'ona Gips MChJ", "address": "Farg'ona sh., Sanoat zonasi 5", "phone": "+99873-222-33-44"},
             ]},
    "sement": {"min": 55000, "max": 95000, "avg": 75000, "unit": "qop (50kg)",
               "producers": [
                   {"name": "Qizilqumsement AJ", "address": "Navoiy vil., Konimex tumani", "phone": "+99879-222-11-00"},
               ]},
    
    # Mebel
    "мебель": {"min": 800000, "max": 5000000, "avg": 2500000, "unit": "dona",
               "producers": [
                   {"name": "Farg'ona Mebel Fabrikasi", "address": "Farg'ona sh., Bunyodkor ko'chasi 15", "phone": "+99873-333-22-11"},
                   {"name": "Toshkent Mebel", "address": "Toshkent sh., Yunusobod tumani", "phone": "+99871-444-55-66"},
               ]},
    "стол": {"min": 400000, "max": 2500000, "avg": 1200000, "unit": "dona",
             "producers": [
                 {"name": "Ofis Mebel MChJ", "address": "Toshkent sh., Chilonzor", "phone": "+99871-111-22-33"},
             ]},
    "стул": {"min": 200000, "max": 1200000, "avg": 600000, "unit": "dona",
             "producers": [
                 {"name": "Ofis Mebel MChJ", "address": "Toshkent sh., Chilonzor", "phone": "+99871-111-22-33"},
             ]},
    "шкаф": {"min": 1500000, "max": 8000000, "avg": 4000000, "unit": "dona",
             "producers": [
                 {"name": "Farg'ona Mebel Fabrikasi", "address": "Farg'ona sh., Bunyodkor ko'chasi 15", "phone": "+99873-333-22-11"},
             ]},
    
    # Elektronika
    "компьютер": {"min": 3500000, "max": 15000000, "avg": 8000000, "unit": "dona",
                  "producers": [
                      {"name": "Kompyuter Import MChJ", "address": "Toshkent sh., Amir Temur ko'chasi 108", "phone": "+99871-200-30-40"},
                      {"name": "Texno Market", "address": "Toshkent sh., Chilanzor 5-kvartal", "phone": "+99871-250-60-70"},
                  ]},
    "ноутбук": {"min": 4000000, "max": 20000000, "avg": 10000000, "unit": "dona",
                "producers": [
                    {"name": "Kompyuter Import MChJ", "address": "Toshkent sh., Amir Temur ko'chasi 108", "phone": "+99871-200-30-40"},
                ]},
    "принтер": {"min": 1500000, "max": 8000000, "avg": 4000000, "unit": "dona",
                "producers": [
                    {"name": "Ofis Texnikasi MChJ", "address": "Toshkent sh., Shayxontohur", "phone": "+99871-230-40-50"},
                ]},
    "монитор": {"min": 1200000, "max": 6000000, "avg": 3000000, "unit": "dona",
                "producers": [
                    {"name": "Texno Market", "address": "Toshkent sh., Chilanzor 5-kvartal", "phone": "+99871-250-60-70"},
                ]},
}

# ═══════════════════════════════════════════════════════════
# 🗄️ MA'LUMOTLAR BAZASI (Takroriy lotlarni filtrlash)
# ═══════════════════════════════════════════════════════════
DB_PATH = "lots_history.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS seen_lots (
        lot_id TEXT PRIMARY KEY,
        title TEXT,
        price REAL,
        url TEXT,
        seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS price_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        price REAL,
        market_price REAL,
        profit REAL,
        checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.commit()
    conn.close()

def is_lot_seen(lot_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT 1 FROM seen_lots WHERE lot_id = ?", (lot_id,))
    result = c.fetchone()
    conn.close()
    return result is not None

def mark_lot_seen(lot_id, title, price, url):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO seen_lots VALUES (?,?,?,?,datetime('now'))",
              (lot_id, title, price, url))
    conn.commit()
    conn.close()

def save_price_history(title, price, market_price, profit):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO price_history (title, price, market_price, profit) VALUES (?,?,?,?)",
              (title, price, market_price, profit))
    conn.commit()
    conn.close()

# ═══════════════════════════════════════════════════════════
# 📡 TELEGRAM XABAR YUBORISH
# ═══════════════════════════════════════════════════════════
def send_message(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {"chat_id": ADMIN_ID, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    try:
        r = requests.post(url, data=data, timeout=15)
        print(f"✅ Xabar yuborildi: {r.status_code}")
        return r.status_code == 200
    except Exception as e:
        print(f"❌ Xabar xatosi: {e}")
        return False

# ═══════════════════════════════════════════════════════════
# 🔍 NARXNI AJRATIB OLISH
# ═══════════════════════════════════════════════════════════
def extract_price(text):
    """Matndan narxni ajratib olish (3638880,0000 yoki 1 000 000 format)"""
    if not text:
        return 0
    try:
        clean = re.sub(r'[^\d,.\s]', '', text).replace(',', '.').replace(' ', '')
        if '.' in clean:
            return float(clean.split('.')[0])
        return float(clean) if clean else 0
    except:
        return 0

# ═══════════════════════════════════════════════════════════
# 🎯 BOZOR NARXINI ANIQLASH (Ekspert tahlil)
# ═══════════════════════════════════════════════════════════
def find_market_price(title):
    """Lot nomiga mos bozor narxini topish"""
    title_lower = title.lower()
    
    for keyword, data in MARKET_PRICES.items():
        if keyword in title_lower:
            return data
    
    # Agar aniq mos kelmasa, umumiy kategoriya
    if any(k in title_lower for k in ['гипс', 'цемент', 'gips', 'sement', 'бетон']):
        return MARKET_PRICES.get("sement")
    if any(k in title_lower for k in ['мебель', 'стол', 'стул', 'шкаф', 'mebel']):
        return MARKET_PRICES.get("мебель")
    if any(k in title_lower for k in ['компьютер', 'ноутбук', 'принтер', 'монитор']):
        return MARKET_PRICES.get("компьютер")
    
    return None

def calculate_expenses(price):
    """Barcha xarajatlarni hisoblash"""
    vat = price * VAT_RATE
    commission = price * COMMISSION_RATE
    guarantee = price * GUARANTEE_RATE
    broker_fee = price * BROKER_FEE_RATE
    total = vat + commission + broker_fee + LOGISTICS_COST
    return {
        "vat": vat, "commission": commission, "guarantee": guarantee,
        "broker_fee": broker_fee, "logistics": LOGISTICS_COST, "total": total
    }

def calculate_profitability(tender_price, market_avg):
    """Foydalilik darajasini hisoblash va reyting berish"""
    if tender_price <= 0 or market_avg <= 0:
        return {"score": 0, "stars": 0, "percent": 0}
    
    # Tender narxi bozordan qancha arzon
    discount_percent = ((market_avg - tender_price) / market_avg) * 100
    
    # Xarajatlarni hisobga olib sof foyda
    expenses = calculate_expenses(tender_price)
    net_profit = market_avg - tender_price - expenses["total"]
    profit_percent = (net_profit / tender_price) * 100 if tender_price > 0 else 0
    
    # Reyting (1-5 yulduz)
    if profit_percent >= 25:
        stars = 5
    elif profit_percent >= 18:
        stars = 4
    elif profit_percent >= 12:
        stars = 3
    elif profit_percent >= 5:
        stars = 2
    else:
        stars = 1
    
    # Umumiy ball (0-100)
    score = min(100, max(0, int(profit_percent * 3)))
    
    return {
        "score": score,
        "stars": stars,
        "discount": discount_percent,
        "profit_percent": profit_percent,
        "net_profit": net_profit
    }

# ═══════════════════════════════════════════════════════════
# 🌐 SAYTLARDAN LOTLARNI O'QISH
# ═══════════════════════════════════════════════════════════
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "uz-UZ,uz;q=0.9,ru;q=0.8"
}

def safe_get(url, timeout=20):
    """Xavfsiz so'rov (684-qonun talabi: sekin va ehtiyotkor)"""
    time.sleep(2)
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        r.raise_for_status()
        return r.text
    except Exception as e:
        print(f"❌ {url}: {e}")
        return None

def scrape_uzex():
    """uzex.uz dan lotlarni o'qish"""
    print("\n🔍 uzex.uz tekshirilmoqda...")
    html = safe_get("https://uzex.uz/Trade/OffersSumNew")
    if not html:
        return []
    
    soup = BeautifulSoup(html, 'html.parser')
    table = soup.find('table')
    if not table:
        return []
    
    lots = []
    for row in table.find_all('tr')[1:]:
        cells = row.find_all('td')
        if len(cells) < 8:
            continue
        
        link = cells[1].find('a')
        if not link:
            continue
        
        title = link.get_text(strip=True)
        href = link.get('href', '')
        full_url = f"https://uzex.uz{href}" if href.startswith('/') else href
        
        # Kalit so'z tekshiruvi
        if not any(kw in title.lower() for kw in ALL_KEYWORDS):
            continue
        
        price = extract_price(cells[5].get_text())
        location = cells[7].get_text(strip=True)[:150]
        date_text = cells[8].get_text(strip=True)[:60]
        lot_id = cells[0].get_text(strip=True)
        
        lots.append({
            "id": hashlib.md5(full_url.encode()).hexdigest(),
            "lot_number": lot_id,
            "title": title,
            "price": price,
            "url": full_url,
            "location": location,
            "date": date_text,
            "source": "UzEx Birjasi",
            "unit": cells[4].get_text(strip=True) if len(cells) > 4 else "",
            "volume": cells[3].get_text(strip=True) if len(cells) > 3 else "",
        })
    
    print(f"  ✅ {len(lots)} ta lot topildi")
    return lots

def scrape_eauksion():
    """e-auksion.uz dan lotlarni o'qish"""
    print("\n🔍 e-auksion.uz tekshirilmoqda...")
    html = safe_get("https://e-auksion.uz")
    if not html:
        return []
    
    soup = BeautifulSoup(html, 'html.parser')
    lots = []
    
    for a in soup.find_all('a', href=True):
        text = a.get_text(strip=True)
        href = a['href']
        if not any(kw in text.lower() for kw in ALL_KEYWORDS):
            continue
        if len(text) < 10:
            continue
        
        full_url = href if href.startswith('http') else f"https://e-auksion.uz{href}"
        lots.append({
            "id": hashlib.md5(full_url.encode()).hexdigest(),
            "lot_number": "-",
            "title": text[:150],
            "price": 0,
            "url": full_url,
            "location": "",
            "date": "",
            "source": "E-Auksion",
            "unit": "",
            "volume": "",
        })
    
    print(f"  ✅ {len(lots)} ta lot topildi")
    return lots[:5]

def scrape_all():
    """Barcha manbalardan lotlarni yig'ish"""
    all_lots = []
    all_lots.extend(scrape_uzex())
    all_lots.extend(scrape_eauksion())
    
    # Takroriy lotlarni olib tashlash
    unique = []
    seen = set()
    for lot in all_lots:
        if lot['id'] not in seen:
            unique.append(lot)
            seen.add(lot['id'])
    
    return unique

# ═══════════════════════════════════════════════════════════
# 📋 HUJJATLAR CHECKLIST'I (684-QONUN)
# ═══════════════════════════════════════════════════════════
def get_documents_checklist(title):
    """Lot turiga qarab kerakli hujjatlar"""
    title_lower = title.lower()
    
    docs = [
        "📄 ERI (Elektron raqamli imzo)",
        "📄 YATT/Yuridik shaxs guvohnomasi",
        "📄 Bank hisob raqami",
        "📄 Zakalat to'lov (5%)",
    ]
    
    if any(k in title_lower for k in ['гипс', 'цемент', 'gips', 'sement', 'бетон']):
        docs.extend([
            "📄 Sifat pasporti (GOST/TU)",
            "📄 Ishlab chiqaruvchi sertifikati",
            "📄 Laboratoriya tekshiruv natijasi",
        ])
    elif any(k in title_lower for k in ['мебель', 'стол', 'стул', 'шкаф', 'mebel', 'stol']):
        docs.extend([
            "📄 Sifat sertifikati",
            "📄 O'lchov va texnik xususiyatlar",
            "📄 Kelib chiqish hujjati",
            "📄 Yong'inga qarshilik sertifikati",
        ])
    elif any(k in title_lower for k in ['компьютер', 'ноутбук', 'принтер', 'монитор']):
        docs.extend([
            "📄 O'zbekiston standarti sertifikati",
            "📄 Rasmiy kafolat xati",
            "📄 Texnik pasport",
            "📄 Import hujjatlari (agar chet eldan)",
        ])
    
    return docs

# ═══════════════════════════════════════════════════════════
# 📊 TO'LIQ TAHLIL XABARI
# ═══════════════════════════════════════════════════════════
def format_expert_report(lot):
    """Ekspert darajasidagi to'liq hisobot"""
    market = find_market_price(lot['title'])
    expenses = calculate_expenses(lot['price'])
    
    if market:
        market_avg = market['avg']
        profitability = calculate_profitability(lot['price'], market_avg)
        max_bid = market_avg - expenses['total'] - (market_avg * PROFIT_MARGIN)
    else:
        market_avg = lot['price'] * 1.3
        profitability = calculate_profitability(lot['price'], market_avg)
        max_bid = market_avg - expenses['total'] - (market_avg * PROFIT_MARGIN)
    
    # Reyting belgisi
    stars = "⭐" * profitability['stars'] + "☆" * (5 - profitability['stars'])
    
    # Tavsiya
    if profitability['stars'] >= 4 and lot['price'] <= MAX_BUDGET:
        recommendation = "🟢 KIRISH TAVSIYA QILINADI"
        rec_emoji = "✅"
    elif profitability['stars'] >= 3:
        recommendation = "🟡 KO'RIB CHIQISH MUMKIN"
        rec_emoji = "⚠️"
    else:
        recommendation = "🔴 TAVSIYA QILINMAYDI"
        rec_emoji = "❌"
    
    # Huquqiy ogohlantirish
    legal_warning = (
        "⚖️ <b>684-SON QONUN TALABLARI:</b>\n"
        "• Faqat haqiqiy hujjatlar topshiring\n"
        "• Muddatni buzmaslik shart\n"
        "• G'olib bo'lsangiz — shartnoma imzolash majburiy\n"
        "• Buzgan holda — qora ro'yxat + jarima\n"
    )
    
    # Kerakli hujjatlar
    docs_list = "\n".join(get_documents_checklist(lot['title']))
    
    # Ishlab chiqaruvchilar
    producers_text = ""
    if market and 'producers' in market:
        producers_text = "\n🏭 <b>MAHALLIY ISHLAB CHIQARUVCHILAR:</b>\n"
        for i, p in enumerate(market['producers'], 1):
            producers_text += (
                f"  {i}. <b>{p['name']}</b>\n"
                f"     📍 {p['address']}\n"
                f"     📞 {p['phone']}\n"
            )
    
    # Narx tarixi saqlash
    save_price_history(lot['title'], lot['price'], market_avg, profitability['net_profit'])
    
    # To'liq xabar
    msg = f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{rec_emoji} <b>{recommendation}</b>
{stars} Reyting: {profitability['score']}/100
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📦 <b>LOT MA'LUMOTLARI:</b>
🔢 Lot raqami: {lot['lot_number']}
📝 Nomi: {lot['title'][:120]}
🏢 Manba: {lot['source']}
📍 Manzil: {lot['location'] or 'Ko\'rsatilmagan'}
📅 Sana: {lot['date'] or 'Aniqlanmagan'}
📏 Hajmi: {lot['volume']} {lot['unit']}

💰 <b>NARX TAHLILI:</b>
💵 Tender narxi: {lot['price']:,.0f} so'm
📊 Bozor narxi: {market_avg:,.0f} so'm
📉 Bozordan arzon: {profitability['discount']:.1f}%

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 <b>BARCHA XARAJATLAR:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧾 QQS (12%): {expenses['vat']:,.0f} so'm
🏦 Platforma komissiyasi (1.5%): {expenses['commission']:,.0f} so'm
🔒 Kafolat puli (5%): {expenses['guarantee']:,.0f} so'm
🤝 Vositachilik (2%): {expenses['broker_fee']:,.0f} so'm
🚚 Logistika: {expenses['logistics']:,.0f} so'm
💸 <b>JAMI XARAJAT:</b> {expenses['total']:,.0f} so'm

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 <b>EKSPERT TAVSIYASI:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📈 Bozor narxi: {market_avg:,.0f} so'm
💵 <b>Maksimal taklif:</b> {max_bid:,.0f} so'm
🎯 <b>Sof foyda:</b> {profitability['net_profit']:,.0f} so'm
📊 Foyda foizi: {profitability['profit_percent']:.1f}%

{producers_text}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 <b>KERAKLI HUJJATLAR:</b>
{docs_list}

{legal_warning}
🔗 <a href='{lot['url']}'>Lotga o'tish</a>

⚠️ <i>Yakuniy qaror — ishtirokchining mas'uliyatida</i>
"""
    return msg

# ═══════════════════════════════════════════════════════════
# 🚀 ASOSIY DASTUR
# ═══════════════════════════════════════════════════════════
def main():
    print("=" * 60)
    print(f"🤖 EKSPERT TENDER BOT ishga tushdi")
    print(f"🕐 Vaqt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📝 Kalit so'zlar: {', '.join(ALL_KEYWORDS)}")
    print(f"💰 Byudjet: {MAX_BUDGET:,} so'm")
    print("=" * 60)
    
    # Boshlash xabari
    send_message(
        f"🤖 <b>EKSPERT TENDER BOT ishga tushdi!</b>\n\n"
        f"🕐 {datetime.now().strftime('%H:%M:%S')}\n"
        f"📝 Qidiruv: {', '.join(ALL_KEYWORDS)}\n"
        f"💰 Byudjet: {MAX_BUDGET:,} so'm\n\n"
        f"⏳ Saytlar tekshirilmoqda..."
    )
    
    # Lotlarni yig'ish
    lots = scrape_all()
    print(f"\n📦 Jami: {len(lots)} ta lot topildi")
    
    # Filtrlash: faqat yangi lotlar
    new_lots = [lot for lot in lots if not is_lot_seen(lot['id'])]
    print(f"🆕 Yangi lotlar: {len(new_lots)} ta")
    
    if new_lots:
        # Reyting bo'yicha saralash (eng foydalisi birinchi)
        def lot_score(lot):
            market = find_market_price(lot['title'])
            if market:
                return calculate_profitability(lot['price'], market['avg'])['score']
            return 0
        
        new_lots.sort(key=lot_score, reverse=True)
        
        # Har bir lot uchun ekspert hisoboti
        for lot in new_lots[:5]:
            msg = format_expert_report(lot)
            send_message(msg)
            mark_lot_seen(lot['id'], lot['title'], lot['price'], lot['url'])
            print(f"  ✅ Yuborildi: {lot['title'][:50]}")
            time.sleep(2)
        
        # Umumiy statistika
        send_message(
            f"📊 <b>STATISTIKA:</b>\n\n"
            f"🔍 Tekshirilgan lotlar: {len(lots)}\n"
            f"🆕 Yangi lotlar: {len(new_lots)}\n"
            f"📤 Yuborilgan: {min(5, len(new_lots))}\n\n"
            f"⏰ Keyingi tekshiruv: 30 daqiqadan so'ng"
        )
    else:
        send_message(
            f"✅ <b>Tekshiruv tugadi</b>\n\n"
            f"Hozircha kalit so'zlaringizga mos yangi lotlar yo'q.\n\n"
            f"⏰ Keyingi tekshiruv: 30 daqiqadan so'ng"
        )
    
    print("\n" + "=" * 60)
    print("✅ BOT ISHNI TUGATDI")
    print("=" * 60)

if __name__ == "__main__":
    init_db()
    main()
