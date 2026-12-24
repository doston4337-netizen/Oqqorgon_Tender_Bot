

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
MAX_BUDGET = int(os.getenv("MAX_BUDGET", "50000000"))
UZBEK_TZ = timezone(timedelta(hours=5))

# ═══════════════════════════════════════════════════════════
# 📖 TARJIMA LUG'ATI
# ═══════════════════════════════════════════════════════════
TRANSLATIONS = {
    "гипс": "gips", "цемент": "sement", "бетон": "beton",
    "мебель": "mebel", "стол": "stol", "стул": "stul", "шкаф": "shkaf",
    "компьютер": "kompyuter", "ноутбук": "noutbuk", "принтер": "printer",
    "офис": "ofis", "бумаг": "qog'oz", "канцеляр": "kanselyariya",
    "ао ": "AJ ", "ооо ": "MChJ ", "мп ": "MP ",
    "г ": "sh.", "ул.": "ko'ch.", "обл.": "vil.",
}

def translate_title(title):
    result = title.lower()
    for ru, uz in TRANSLATIONS.items():
        result = result.replace(ru, uz)
    return result.title()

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
# 🎯 KALIT SO'ZLAR
# ═══════════════════════════════════════════════════════════
KEYWORDS = [
    "gips", "sement", "mebel", "stol", "stul", "kompyuter",
    "noutbuk", "printer", "ofis", "qog'oz", "kanselyariya",
    "гипс", "цемент", "мебель", "стол", "стул", "шкаф",
    "компьютер", "ноутбук", "принтер", "офис", "бумаг", "канцеляр"
]

# ═══════════════════════════════════════════════════════════
# 📡 TELEGRAM
# ═══════════════════════════════════════════════════════════
def send_msg(text):
    url = "https://api.telegram.org/bot" + BOT_TOKEN + "/sendMessage"
    data = {"chat_id": ADMIN_ID, "text": text, "parse_mode": "HTML"}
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
# 📊 STATISTIKA
# ═══════════════════════════════════════════════════════════
def load_statistics():
    try:
        with open("data/statistics.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {
            "total_participated": 0,
            "total_won": 0,
            "total_lost": 0,
            "total_profit": 0,
            "total_expenses": 0,
            "lots": []
        }

def save_statistics(stats):
    os.makedirs("data", exist_ok=True)
    with open("data/statistics.json", "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)

def add_participated_lot(lot):
    stats = load_statistics()
    stats["total_participated"] += 1
    
    price = lot["price"]
    vat = price * VAT_RATE
    commission = price * COMMISSION_RATE
    guarantee = price * GUARANTEE_RATE
    broker = price * BROKER_FEE
    total_expenses = vat + commission + guarantee + broker + LOGISTICS
    
    stats["total_expenses"] += total_expenses
    
    stats["lots"].append({
        "id": lot["id"],
        "title": lot["title_uz"],
        "price": price,
        "expenses": total_expenses,
        "result": "pending",
        "date": datetime.now(UZBEK_TZ).strftime("%Y-%m-%d %H:%M:%S")
    })
    
    save_statistics(stats)
    return stats

# ═══════════════════════════════════════════════════════════
# 🌐 SAYTDAN LOT O'QISH
# ═══════════════════════════════════════════════════════════
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "uz-UZ,uz;q=0.9,ru;q=0.8"
}

def safe_get(url):
    try:
        time.sleep(2)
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
# 📊 EKSPERT HISOBOT
# ═══════════════════════════════════════════════════════════
def format_lot(lot):
    price = lot["price"]
    
    vat = price * VAT_RATE
    comm = price * COMMISSION_RATE
    guar = price * GUARANTEE_RATE
    broker = price * BROKER_FEE
    total = vat + comm + guar + broker + LOGISTICS
    
    market = price * 1.3 if price > 0 else 0
    max_bid = market - total - (market * PROFIT)
    profit_amount = market - max_bid - total
    
    rating = calc_rating(price, market)
    stars = "⭐" * rating + "☆" * (5 - rating)
    
    if rating >= 4 and price <= MAX_BUDGET:
        rec = "🟢 KIRISH TAVSIYA QILINADI"
    elif rating >= 3:
        rec = "🟡 KO'RIB CHIQISH MUMKIN"
    else:
        rec = "🔴 TAVSIYA QILINMAYDI"
    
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

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚖️ <b>684-SON QONUN:</b>
• Faqat haqiqiy hujjatlar
• Muddatni buzmaslik
• G'olib bo'lsangiz — shartnoma majburiy
• Buzgan holda — qora ro'yxat + jarima

🔗 <a href='{lot['url']}'>Lotga o'tish</a>

⏰ {now_uz} (Toshkent)
"""
    return msg

# ═══════════════════════════════════════════════════════════
# 🎯 BOSHLANG'ICH MASLAHATLAR
# ═══════════════════════════════════════════════════════════
def get_beginner_tips():
    return """
📚 <b>BOSHLANG'ICH MASLAHATLAR:</b>

1️⃣ <b>Kichik lotlardan boshlang</b>
   - 2-10 mln so'mlik lotlar
   - Tajriba orttiring
   - Xatolardan o'rganing

2️⃣ <b>Hujjatlarni tayyorlang</b>
   - ERI (Elektron raqamli imzo)
   - YATT guvohnomasi
   - Bank hisob raqami
   - Sifat sertifikatlari

3️⃣ <b>Zakalatni hisoblang</b>
   - Lot narxining 5%
   - Yutmasangiz qaytadi
   - 2 mln bilan 4 ta lotda ishtirok

4️⃣ <b>Bozor narxini tekshiring</b>
   - Mahalliy ishlab chiqaruvchilar
   - Raqobatchilar narxlari
   - Foyda marjasini hisoblang

5️⃣ <b>684-qonunga rioya qiling</b>
   - Faqat haqiqiy hujjatlar
   - Muddatni buzmaslik
   - Shartnomani bajarmaslik = qora ro'yxat

6️⃣ <b>Statistikani kuzating</b>
   - Qancha lotda qatnashdingiz
   - Qanchasida yutdingiz
   - Qancha foyda/qarzdorlik
"""

# ═══════════════════════════════════════════════════════════
# 🚀 ASOSIY DASTUR
# ═══════════════════════════════════════════════════════════
def main():
    now_uz = datetime.now(UZBEK_TZ).strftime("%Y-%m-%d %H:%M:%S")
    print("=" * 60)
    print(f"🤖 EKSPERT BOT: {now_uz}")
    print(f"💰 Byudjet: {MAX_BUDGET:,} so'm")
    print("=" * 60)
    
    # Boshlash xabari
    send_msg(
        f"🤖 <b>EKSPERT TENDER BOT</b>\n\n"
        f"🕐 Vaqt: {now_uz} (Toshkent)\n"
        f"💰 Byudjet: {MAX_BUDGET:,} so'm\n"
        f"🌐 Saytlar tekshirilmoqda...\n\n"
        f"⏳ Kutilmoqda..."
    )
    
    # Lotlarni yig'ish
    lots = scrape_uzex()
    print(f"\n📦 Jami: {len(lots)} ta lot")
    
    if not lots:
        send_msg(
            f"✅ <b>Tekshiruv tugadi</b>\n\n"
            f"Byudjetingizga ({MAX_BUDGET:,} so'm) mos lotlar topilmadi.\n\n"
            f"⏰ Keyingi tekshiruv: 30 daqiqadan so'ng\n"
            f"🕐 {now_uz} (Toshkent)"
        )
        return
    
    # JSON ga saqlash
    save_to_json(lots)
    
    # Statistikaga qo'shish
    stats = load_statistics()
    for lot in lots[:5]:
        add_participated_lot(lot)
    
    # Eng yaxshi lotlarni yuborish
    best = [l for l in lots if calc_rating(l["price"], l["price"] * 1.3) >= 4]
    best.sort(key=lambda x: x["price"] * 0.3, reverse=True)
    
    if best:
        msg = f"🏆 <b>ENG YAXSHI LOTLAR ({len(best)} ta)</b>\n\n"
        for i, lot in enumerate(best[:5], 1):
            rating = calc_rating(lot["price"], lot["price"] * 1.3)
            stars = "⭐" * rating
            msg += f"{i}. {stars} <b>{lot['title_uz'][:60]}</b>\n"
            msg += f"   💰 {lot['price']:,.0f} so'm\n"
            msg += f"   📍 {lot['location'][:50]}\n"
            msg += f"   🔗 <a href='{lot['url']}'>Batafsil</a>\n\n"
        msg += f"\n🕐 {now_uz} (Toshkent)"
        send_msg(msg)
    
    # Batafsil hisobot (faqat birinchi 3 lot)
    for lot in lots[:3]:
        msg = format_lot(lot)
        send_msg(msg)
        time.sleep(2)
    
    # Boshlang'ich maslahatlar (faqat birinchi marta)
    if stats["total_participated"] <= 5:
        send_msg(get_beginner_tips())
    
    # Statistika hisoboti
    stats = load_statistics()
    stats_msg = f"""
📊 <b>STATISTIKA HISOBOTI:</b>

🔢 Jami qatnashgan lotlar: {stats['total_participated']}
✅ Yutilgan: {stats['total_won']}
❌ Yutqazilgan: {stats['total_lost']}
⏳ Kutilmoqda: {stats['total_participated'] - stats['total_won'] - stats['total_lost']}

💰 Jami xarajatlar: {stats['total_expenses']:,.0f} so'm
📈 Jami foyda: {stats['total_profit']:,.0f} so'm

🕐 {now_uz} (Toshkent)
"""
    send_msg(stats_msg)
    
    print("\n✅ BOT TUGATDI")

if __name__ == "__main__":
    main()
