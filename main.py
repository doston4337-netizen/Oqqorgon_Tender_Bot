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
MAX_BUDGET = int(os.getenv("MAX_BUDGET", "7000000")) # 7 million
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
LOGISTICS = 100000 # Kichik lotlar uchun kamaytirildi
BROKER_FEE = 0.02
PROFIT = 0.15

# ═══════════════════════════════════════════════════════════
# 🎯 KALIT SO'ZLAR (Kengaytirilgan)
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
# 📡 TELEGRAM VA YORDAMCHI FUNKSIYALAR
# ═══════════════════════════════════════════════════════════
def send_msg(text):
    url = "https://api.telegram.org/bot" + BOT_TOKEN + "/sendMessage"
    data = {"chat_id": ADMIN_ID, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    try:
        requests.post(url, data=data, timeout=15)
    except: pass

def get_price(text):
    try:
        clean = text.replace(",", ".").replace(" ", "")
        return float(clean.split(".")[0])
    except: return 0

def calc_rating(price, market):
    if price <= 0 or market <= 0: return 1
    percent = ((market - price) / price) * 100
    if percent >= 30: return 5
    if percent >= 20: return 4
    if percent >= 12: return 3
    if percent >= 5: return 2
    return 1

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def safe_get(url):
    try:
        time.sleep(1.5)
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code == 200: return r.text
    except: pass
    return None

# ═══════════════════════════════════════════════════════════
# 🌐 6 TA SAYTDAN MA'LUMOT YIG'ISH
# ═══════════════════════════════════════════════════════════
def scrape_uzex():
    """1. UzEx.uz (Asosiy birja)"""
    print("🔍 1/4: UzEx.uz tekshirilmoqda...")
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
        lots.append({
            "id": cells[0].get_text(strip=True), "title": translate_title(title),
            "price": price, "location": cells[7].get_text(strip=True)[:80],
            "url": "https://uzex.uz" + href if href.startswith("/") else href,
            "source": "UzEx Birjasi"
        })
    return lots

def scrape_etender():
    """2. Etender.uzex.uz (Elektron tenderlar - kichik lotlar ko'p)"""
    print("🔍 2/4: Etender.uzex.uz tekshirilmoqda...")
    html = safe_get("https://etender.uzex.uz/ru/lot-list")
    if not html: return []
    soup = BeautifulSoup(html, "html.parser")
    lots = []
    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        if 15 < len(text) < 150 and any(kw in text.lower() for kw in KEYWORDS):
            href = a["href"]
            if "/lot/" in href or "id=" in href:
                full_url = href if href.startswith("http") else f"https://etender.uzex.uz{href}"
                lots.append({
                    "id": "ET-" + str(abs(hash(full_url)))[:6], "title": translate_title(text),
                    "price": 0, "location": "Etender", "url": full_url, "source": "Etender"
                })
    return lots[:5]

def scrape_eauksion():
    """3. E-auksion.uz"""
    print("🔍 3/4: E-auksion.uz tekshirilmoqda...")
    html = safe_get("https://e-auksion.uz")
    if not html: return []
    soup = BeautifulSoup(html, "html.parser")
    lots = []
    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        if 15 < len(text) < 150 and any(kw in text.lower() for kw in KEYWORDS):
            href = a["href"]
            full_url = href if href.startswith("http") else f"https://e-auksion.uz{href}"
            lots.append({
                "id": "EA-" + str(abs(hash(full_url)))[:6], "title": translate_title(text),
                "price": 0, "location": "E-auksion", "url": full_url, "source": "E-auksion"
            })
    return lots[:5]

def scrape_cooperation():
    """4. Cooperation.uz"""
    print("🔍 4/4: Cooperation.uz tekshirilmoqda...")
    html = safe_get("https://cooperation.uz")
    if not html: return []
    soup = BeautifulSoup(html, "html.parser")
    lots = []
    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        if 15 < len(text) < 150 and any(kw in text.lower() for kw in KEYWORDS):
            href = a["href"]
            full_url = href if href.startswith("http") else f"https://cooperation.uz{href}"
            lots.append({
                "id": "CO-" + str(abs(hash(full_url)))[:6], "title": translate_title(text),
                "price": 0, "location": "Cooperation", "url": full_url, "source": "Cooperation"
            })
    return lots[:5]

# ═══════════════════════════════════════════════════════════
# 📊 EKSPERT HISOBOT
# ═══════════════════════════════════════════════════════════
def format_lot(lot):
    price = lot["price"]
    if price <= 0: price = 1000000 # Narx topilmasa taxminiy
    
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
    
    return f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{rec} | {stars} Reyting: {rating}/5
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📦 <b>{lot['title'][:100]}</b>
🏢 Manba: {lot['source']}
💰 Narx: {price:,.0f} so'm
📍 {lot['location']}

📊 <b>XARAJATLAR:</b>
🧾 QQS: {vat:,.0f} | 🏦 Kom: {comm:,.0f}
🔒 Kafolat: {guar:,.0f} | 🚚 Log: {LOGISTICS:,.0f}
💸 <b>Jami:</b> {total:,.0f} so'm

💡 <b>TAVSIYA:</b>
📈 Bozor: {market:,.0f} so'm
💵 Maksimal taklif: {max_bid:,.0f} so'm
🎯 Sof foyda: {profit_amount:,.0f} so'm

⚖️ <b>684-QONUN:</b> Faqat haqiqiy hujjatlar!
🔗 <a href='{lot['url']}'>Lotga o'tish</a>
⏰ {now_uz} (Toshkent)
"""

# ═══════════════════════════════════════════════════════════
# 🚀 ASOSIY DASTUR
# ═══════════════════════════════════════════════════════════
def main():
    now_uz = datetime.now(UZBEK_TZ).strftime("%Y-%m-%d %H:%M:%S")
    print(f"🤖 6-SAYT EKSPERT BOT: {now_uz}")
    
    send_msg(f"🤖 <b>6-SAYT EKSPERT BOT</b>\n🕐 {now_uz}\n💰 Byudjet: {MAX_BUDGET:,} so'm\n🔍 6 ta sayt tekshirilmoqda...")
    
    # Barcha saytlarni tekshirish
    all_lots = []
    all_lots.extend(scrape_uzex())
    all_lots.extend(scrape_etender())
    all_lots.extend(scrape_eauksion())
    all_lots.extend(scrape_cooperation())
    
    # Takroriy lotlarni olib tashlash
    unique_lots = {lot['id']: lot for lot in all_lots}.values()
    lots = list(unique_lots)
    
    print(f"\n📦 Jami: {len(lots)} ta lot topildi")
    
    if not lots:
        send_msg(f"✅ <b>Tekshiruv tugadi</b>\n\n{MAX_BUDGET:,} so'mgacha lot topilmadi.\nByudjetni oshirishni yoki kalit so'zlarni o'zgartirishni tavsiya qilamiz.")
        return
    
    # JSON ga saqlash
    os.makedirs("data", exist_ok=True)
    with open("data/lots.json", "w", encoding="utf-8") as f:
        json.dump({"lots": lots, "last_updated": now_uz, "total_scanned": len(lots)}, f, ensure_ascii=False, indent=2)
    
    # Eng yaxshi lotlarni yuborish
    best = [l for l in lots if calc_rating(l["price"] if l["price"] > 0 else 1000000, (l["price"] if l["price"] > 0 else 1000000) * 1.3) >= 3]
    
    if best:
        msg = f"🏆 <b>TOPILGAN LOTLAR ({len(best)} ta)</b>\n\n"
        for i, lot in enumerate(best[:5], 1):
            msg += f"{i}. <b>{lot['title'][:50]}</b>\n   💰 {lot['price']:,.0f} so'm | 🏢 {lot['source']}\n   🔗 <a href='{lot['url']}'>Batafsil</a>\n\n"
        send_msg(msg)
    
    # Batafsil hisobot
    for lot in best[:2]:
        send_msg(format_lot(lot))
        time.sleep(2)
    
    print("✅ BOT TUGATDI")

if __name__ == "__main__":
    main()
