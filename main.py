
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
    "офис": "ofis", "бумаг": "qog'oz", "ручка": "ruchka",
    "продукт": "mahsulot", "молоко": "sut", "хлеб": "non",
    "масло": "yog'", "сахар": "shakar", "мука": "un",
    "одежд": "kiyim", "обувь": "poyabzal", "топлив": "yoqilg'i",
    "ао ": "AJ ", "ооо ": "MChJ ", "мп ": "MP ",
    "г.": "sh.", "ул.": "ko'ch.", "обл.": "vil.",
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
LOGISTICS = 150000
BROKER_FEE = 0.02
PROFIT = 0.15

# ═══════════════════════════════════════════════════════════
# 🎯 KALIT SO'ZLAR
# ═══════════════════════════════════════════════════════════
KEYWORDS = [
    "gips", "sement", "mebel", "stol", "stul", "kompyuter",
    "noutbuk", "printer", "ofis", "qog'oz", "ruchka", "mahsulot",
    "non", "sut", "yog'", "kiyim", "poyabzal", "dori", "maska",
    "гипс", "цемент", "мебель", "стол", "стул", "шкаф",
    "компьютер", "ноутбук", "принтер", "офис", "бумаг",
    "продукт", "молоко", "хлеб", "масло", "одежд", "обувь"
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
    if price <= 0 or market <= 0: return 1
    percent = ((market - price) / price) * 100
    if percent >= 30: return 5
    if percent >= 20: return 4
    if percent >= 12: return 3
    if percent >= 5: return 2
    return 1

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
        if r.status_code == 200: return r.text
    except: pass
    return None

def scrape_uzex():
    """Asosiy sahifadan lotlar ro'yxatini olish"""
    print("🔍 UzEx.uz tekshirilmoqda...")
    html = safe_get("https://uzex.uz/Trade/OffersSumNew")
    if not html: return []
    
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table")
    if not table: return []
    
    lots = []
    for row in table.find_all("tr")[1:]:
        cells = row.find_all("td")
        if len(cells) < 8: continue
        link = cells[1].find("a")
        if not link: continue
        
        title = link.get_text(strip=True)
        if not any(kw in title.lower() for kw in KEYWORDS): continue
        
        price = get_price(cells[5].get_text())
        if price <= 0 or price > MAX_BUDGET: continue
        
        href = link.get("href", "")
        full_url = "https://uzex.uz" + href if href.startswith("/") else href
        
        lots.append({
            "id": cells[0].get_text(strip=True),
            "title_ru": title,
            "title_uz": translate_title(title),
            "price": price,
            "location": cells[7].get_text(strip=True)[:100],
            "date": cells[8].get_text(strip=True)[:50],
            "url": full_url,
            "source": "UzEx Birjasi"
        })
    print(f"  ✅ {len(lots)} ta lot topildi")
    return lots

def get_lot_details(url):
    """Lot sahifasidan to'liq ma'lumot olish (kontaktlar, hujjatlar)"""
    print(f"  📋 Lot tafsilotlari olinmoqda: {url}")
    html = safe_get(url)
    if not html:
        return {"contact": "Topilmadi", "specs": "Topilmadi", "documents": []}
    
    soup = BeautifulSoup(html, "html.parser")
    
    # Kontakt ma'lumotlarini qidirish
    contact = "Topilmadi"
    for tag in soup.find_all(['a', 'span', 'div']):
        text = tag.get_text(strip=True)
        if '+998' in text or 'tel:' in text.lower():
            contact = text
            break
    
    # Spetsifikatsiya
    specs = ""
    for p in soup.find_all('p'):
        text = p.get_text(strip=True)
        if len(text) > 20 and len(text) < 500:
            specs = text[:300]
            break
    
    # Kerakli hujjatlar
    documents = []
    for li in soup.find_all('li'):
        text = li.get_text(strip=True)
        if len(text) > 10 and len(text) < 200:
            documents.append(text[:100])
    
    return {
        "contact": contact,
        "specs": specs,
        "documents": documents[:5]
    }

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
            "id": lot["id"], "title": lot["title_uz"], "price": price,
            "market_price": market, "location": lot["location"],
            "date": lot["date"], "url": lot["url"], "source": lot["source"],
            "rating": rating, "profit_percent": ((market - price) / price * 100) if price > 0 else 0
        })
    os.makedirs("data", exist_ok=True)
    with open("data/lots.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ═══════════════════════════════════════════════════════════
# 📊 TO'LIQ EKSPERT HISOBOT
# ═══════════════════════════════════════════════════════════
def format_full_lot(lot, details):
    price = lot["price"]
    vat = price * VAT_RATE
    comm = price * COMMISSION_RATE
    guar = price * GUARANTEE_RATE
    broker = price * BROKER_FEE
    total = vat + comm + guar + broker + LOGISTICS
    
    market = price * 1.3
    max_bid = market - total - (market * PROFIT)
    profit_amount = market - max_bid - total
    
    rating = calc_rating(price, market)
    stars = "⭐" * rating + "☆" * (5 - rating)
    
    if rating >= 4: rec = "🟢 KIRISH TAVSIYA QILINADI"
    elif rating >= 3: rec = "🟡 KO'RIB CHIQISH MUMKIN"
    else: rec = "🔴 TAVSIYA QILINMAYDI"
    
    now_uz = datetime.now(UZBEK_TZ).strftime("%Y-%m-%d %H:%M:%S")
    
    # Kontaktlar
    contact_text = f"📞 <b>Kontakt:</b> {details['contact']}\n" if details['contact'] != "Topilmadi" else ""
    
    # Spetsifikatsiya
    specs_text = f"📋 <b>Spetsifikatsiya:</b> {details['specs'][:200]}\n" if details['specs'] else ""
    
    # Hujjatlar
    docs_text = ""
    if details['documents']:
        docs_text = "📄 <b>Kerakli hujjatlar:</b>\n" + "\n".join([f"  • {d}" for d in details['documents'][:3]]) + "\n"
    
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
{contact_text}{specs_text}{docs_text}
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
📊 Foyda foizi: {((market-price)/price*100):.1f}%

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
# 🚀 ASOSIY DASTUR
# ═══════════════════════════════════════════════════════════
def main():
    now_uz = datetime.now(UZBEK_TZ).strftime("%Y-%m-%d %H:%M:%S")
    print("=" * 60)
    print(f"🤖 TO'LIQ EKSPERT BOT: {now_uz}")
    print(f"💰 Byudjet: {MAX_BUDGET:,} so'm")
    print("=" * 60)
    
    send_msg(
        f"🤖 <b>TO'LIQ EKSPERT TENDER BOT</b>\n\n"
        f"🕐 Vaqt: {now_uz} (Toshkent)\n"
        f"💰 Byudjet: {MAX_BUDGET:,} so'm\n"
        f"🔍 Lotlar qidirilmoqda...\n\n"
        f"⏳ Kutilmoqda..."
    )
    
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
    
    save_to_json(lots)
    
    # Eng yaxshi lotlarni tanlash
    best = [l for l in lots if calc_rating(l["price"], l["price"] * 1.3) >= 3]
    best.sort(key=lambda x: x["price"] * 0.3, reverse=True)
    
    if best:
        msg = f"🏆 <b>TOPILGAN LOTLAR ({len(best)} ta)</b>\n\n"
        for i, lot in enumerate(best[:5], 1):
            rating = calc_rating(lot["price"], lot["price"] * 1.3)
            stars = "⭐" * rating
            msg += f"{i}. {stars} <b>{lot['title_uz'][:60]}</b>\n"
            msg += f"   💰 {lot['price']:,.0f} so'm\n"
            msg += f"   📍 {lot['location'][:50]}\n"
            msg += f"   🔗 <a href='{lot['url']}'>Batafsil</a>\n\n"
        msg += f"\n🕐 {now_uz} (Toshkent)"
        send_msg(msg)
    
    # Har bir lot uchun to'liq ma'lumot olish
    for lot in best[:3]:
        details = get_lot_details(lot["url"])
        msg = format_full_lot(lot, details)
        send_msg(msg)
        time.sleep(3)
    
    print("\n✅ BOT TUGATDI")

if __name__ == "__main__":
    main()
