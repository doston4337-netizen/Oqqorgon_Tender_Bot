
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
MAX_BUDGET = int(os.getenv("MAX_BUDGET", "50000000")) # 50 mln ga oshirdik
UZBEK_TZ = timezone(timedelta(hours=5))

# ═══════════════════════════════════════════════════════════
# 📖 TARJIMA LUG'ATI
# ═══════════════════════════════════════════════════════════
TRANSLATIONS = {
    "гипс": "gips", "цемент": "sement", "бетон": "beton", "кирпич": "g'isht",
    "мебель": "mebel", "стол": "stol", "стул": "stul", "шкаф": "shkaf",
    "компьютер": "kompyuter", "ноутбук": "noutbuk", "принтер": "printer",
    "монитор": "monitor", "мышь": "sichqoncha", "клавиатур": "klaviatura",
    "бумаг": "qog'oz", "ручка": "ruchka", "папк": "papka", "конверт": "konvert",
    "мыло": "sovun", "шампунь": "shampun", "порошок": "kukun", "дезинфекция": "dezinfeksiya",
    "одежд": "kiyim", "обувь": "poyabzal", "форма": "forma",
    "краска": "bo'yoq", "лак": "lak", "арматура": "armatura", "труба": "truba",
    "доска": "taxta", "фанера": "fanera", "профил": "profil", "лист": "list",
    "ао ": "AJ ", "ооо ": "MChJ ", "мп ": "MP ", "г.": "sh.", "ул.": "ko'ch.",
}

def translate_title(title):
    result = title.lower()
    for ru, uz in TRANSLATIONS.items():
        result = result.replace(ru, uz)
    return result.title()

# ═══════════════════════════════════════════════════════════
# 💰 MOLIYAVIY STAVKALAR (2026-yil)
# ═══════════════════════════════════════════════════════════
VAT_RATE = 0.12
COMMISSION_RATE = 0.015
GUARANTEE_RATE = 0.05
BROKER_FEE = 0.02
PROFIT_MARGIN = 0.15

# ═══════════════════════════════════════════════════════════
# 🎯 KALIT SO'ZLAR (Sizning sohangiz)
# ═══════════════════════════════════════════════════════════
KEYWORDS = [
    # Qurilish
    "gips", "sement", "beton", "g'isht", "armatura", "qum", "shag'al", "bo'yoq", "lak",
    "truba", "profil", "list", "taxta", "fanera", "mix", "vint", "shifer",
    # Ofis va Elektronika
    "kompyuter", "noutbuk", "printer", "monitor", "sichqoncha", "klaviatura", "kartrij",
    "stol", "stul", "shkaf", "mebel", "qog'oz", "ruchka", "papka", "konvert", "daftar",
    # Tozalash
    "sovun", "shampun", "kukun", "dezinfeksiya", "toalet", "pol", "oyna", "salfetka",
    # Kiyim
    "kiyim", "poyabzal", "forma", "kostyum", "ko'ylak", "shim",
    # Ruscha variantlar
    "гипс", "цемент", "бетон", "кирпич", "арматура", "краска", "лак", "труба", "профил",
    "мебель", "стол", "стул", "шкаф", "компьютер", "ноутбук", "принтер", "монитор",
    "бумаг", "ручка", "папк", "мыло", "шампунь", "порошок", "дезинфекция", "одежд", "обувь"
]

# ═══════════════════════════════════════════════════════════
# 🏭 BOZOR NARXLARI BAZASI (1 birlik uchun)
# ═══════════════════════════════════════════════════════════
MARKET_DB = {
    "sement": {"price_per_unit": 75000, "unit": "qop (50kg)", "producers": ["Qizilqumsement AJ", "Akhangaransement"]},
    "gips": {"price_per_unit": 65000, "unit": "qop (25kg)", "producers": ["Farg'ona Gips MChJ"]},
    "beton": {"price_per_unit": 450000, "unit": "m3", "producers": ["Toshkent Beton MChJ"]},
    "g'isht": {"price_per_unit": 1200, "unit": "dona", "producers": ["Samarqand G'isht Zavodi"]},
    "armatura": {"price_per_unit": 8500000, "unit": "tonna", "producers": ["Uzmetkombinat AJ"]},
    "bo'yoq": {"price_per_unit": 45000, "unit": "kg", "producers": ["Toshkent Bo'yoq MChJ"]},
    "kompyuter": {"price_per_unit": 6000000, "unit": "dona", "producers": ["Texno Market", "Kompyuter Import"]},
    "noutbuk": {"price_per_unit": 8000000, "unit": "dona", "producers": ["Texno Market"]},
    "printer": {"price_per_unit": 3000000, "unit": "dona", "producers": ["Ofis Texnikasi MChJ"]},
    "mebel": {"price_per_unit": 2500000, "unit": "dona", "producers": ["Farg'ona Mebel Fabrikasi"]},
    "stol": {"price_per_unit": 1200000, "unit": "dona", "producers": ["Ofis Mebel MChJ"]},
    "stul": {"price_per_unit": 600000, "unit": "dona", "producers": ["Ofis Mebel MChJ"]},
    "qog'oz": {"price_per_unit": 25000, "unit": "dona (500 varaq)", "producers": ["Qog'oz Fabrikasi MChJ"]},
    "sovun": {"price_per_unit": 15000, "unit": "kg", "producers": ["Toshkent Sovun MChJ"]},
    "dezinfeksiya": {"price_per_unit": 35000, "unit": "litr", "producers": ["Dez MChJ"]},
}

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

def get_volume(text):
    try:
        clean = text.replace(",", ".").replace(" ", "")
        return float(clean)
    except: return 1

def detect_lot_type(title):
    title_lower = title.lower()
    for key in MARKET_DB.keys():
        if key in title_lower:
            return key
    return None

# ═══════════════════════════════════════════════════════════
# 🌐 SAYTLARDAN LOT O'QISH
# ═══════════════════════════════════════════════════════════
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def safe_get(url):
    try:
        time.sleep(1.5)
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code == 200: return r.text
    except: pass
    return None

def scrape_uzex():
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
        volume = get_volume(cells[3].get_text()) if len(cells) > 3 else 1
        unit = cells[4].get_text(strip=True) if len(cells) > 4 else "dona"
        
        if price <= 0 or price > MAX_BUDGET: continue
        
        location = cells[7].get_text(strip=True)[:100]
        date_text = cells[8].get_text(strip=True)[:50]
        lot_num = cells[0].get_text(strip=True)
        href = link.get("href", "")
        full_url = "https://uzex.uz" + href if href.startswith("/") else href
        
        lots.append({
            "id": lot_num, "title_ru": title, "title_uz": translate_title(title),
            "price": price, "volume": volume, "unit": unit,
            "location": location, "date": date_text, "url": full_url, "source": "UzEx Birjasi"
        })
    print(f"  ✅ {len(lots)} ta lot")
    return lots

def scrape_etender():
    print("🔍 Etender.uzex.uz tekshirilmoqda...")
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
                    "id": "ET-" + str(abs(hash(full_url)))[:6], "title_ru": text, "title_uz": translate_title(text),
                    "price": 0, "volume": 1, "unit": "dona", "location": "Etender", "date": "", "url": full_url, "source": "Etender"
                })
    return lots[:5]

def scrape_eauksion():
    print("🔍 E-auksion.uz tekshirilmoqda...")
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
                "id": "EA-" + str(abs(hash(full_url)))[:6], "title_ru": text, "title_uz": translate_title(text),
                "price": 0, "volume": 1, "unit": "dona", "location": "E-auksion", "date": "", "url": full_url, "source": "E-auksion"
            })
    return lots[:5]

def scrape_cooperation():
    print("🔍 Cooperation.uz tekshirilmoqda...")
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
                "id": "CO-" + str(abs(hash(full_url)))[:6], "title_ru": text, "title_uz": translate_title(text),
                "price": 0, "volume": 1, "unit": "dona", "location": "Cooperation", "date": "", "url": full_url, "source": "Cooperation"
            })
    return lots[:5]

# ═══════════════════════════════════════════════════════════
# 📋 LOT SAHIFASIDAN KONTAKT OLISH
# ═══════════════════════════════════════════════════════════
def get_lot_contacts(url):
    html = safe_get(url)
    if not html: return {"buyer": "Noma'lum", "phone": "Topilmadi"}
    soup = BeautifulSoup(html, "html.parser")
    phone = "Topilmadi"
    for tag in soup.find_all(['a', 'span', 'div', 'p']):
        text = tag.get_text(strip=True)
        if '+998' in text and len(text) < 30:
            phone = text; break
        if 'tel:' in str(tag.get('href', '')):
            phone = tag.get('href', '').replace('tel:', ''); break
    buyer = "Noma'lum"
    for tag in soup.find_all(['h1', 'h2', 'h3', 'strong', 'b']):
        text = tag.get_text(strip=True)
        if len(text) > 5 and len(text) < 100 and ('AJ' in text or 'MChJ' in text or 'MP' in text):
            buyer = text; break
    return {"buyer": buyer, "phone": phone}

# ═══════════════════════════════════════════════════════════
# 📊 TO'LIQ EKSPERT HISOBOT (XATOSIZ MATEMATIKA)
# ═══════════════════════════════════════════════════════════
def format_expert_report(lot):
    price = lot["price"]
    volume = lot["volume"]
    unit = lot["unit"]
    
    lot_type = detect_lot_type(lot["title_uz"].lower())
    
    # Bozor narxi hisobi (XATO TUZATILDI: volume ko'paytirildi)
    if lot_type and lot_type in MARKET_DB:
        market_data = MARKET_DB[lot_type]
        market_price_per_unit = market_data["price_per_unit"]
        total_market_value = market_price_per_unit * volume
        producers = market_data["producers"]
    else:
        market_price_per_unit = price / volume
        total_market_value = price * 1.25 # 25% foyda
        producers = ["Mahalliy ishlab chiqaruvchi"]
    
    # Xarajatlar (XATO TUZATILDI: Logistika narxning 10% i qilib olindi)
    vat = price * VAT_RATE
    comm = price * COMMISSION_RATE
    guar = price * GUARANTEE_RATE
    broker = price * BROKER_FEE
    logistics = price * 0.10 # 10% logistika (xavfsiz hisob)
    total_expenses = vat + comm + guar + broker + logistics
    
    # Foyda hisobi
    profit = total_market_value - price - total_expenses
    profit_percent = (profit / price) * 100 if price > 0 else 0
    
    # Maksimal taklif (15% foyda qolishi uchun)
    max_bid = total_market_value - total_expenses - (total_market_value * PROFIT_MARGIN)
    
    # Reyting
    if profit_percent >= 25: stars = 5; rec = "🟢 KIRISH TAVSIYA QILINADI (A'LO)"
    elif profit_percent >= 15: stars = 4; rec = "🟢 KIRISH TAVSIYA QILINADI"
    elif profit_percent >= 8: stars = 3; rec = "🟡 KO'RIB CHIQISH MUMKIN"
    elif profit_percent >= 0: stars = 2; rec = "🟡 EHTIYOT BO'LING"
    else: stars = 1; rec = "🔴 TAVSIYA QILINMAYDI (ZARAR)"
    
    stars_text = "⭐" * stars + "☆" * (5 - stars)
    contacts = get_lot_contacts(lot["url"])
    now_uz = datetime.now(UZBEK_TZ).strftime("%Y-%m-%d %H:%M:%S")
    
    producers_text = "\n🏭 <b>BIRINCHI QO'L ISHLAB CHIQARUVCHILAR:</b>\n"
    for i, p in enumerate(producers, 1):
        producers_text += f"  {i}. <b>{p}</b>\n"
    
    msg = f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{rec}
{stars_text} Reyting: {stars}/5 | Foyda: {profit_percent:.1f}%
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📦 <b>LOT MA'LUMOTLARI:</b>
🔢 Lot raqami: {lot['id']}
📝 Nomi: {lot['title_uz'][:100]}
🏢 Manba: {lot['source']}
💰 Tender narxi: {price:,.0f} so'm
📏 Hajmi: {volume} {unit}
📍 Manzil: {lot['location'][:80]}
📅 Sana: {lot['date']}

👤 <b>BUYURTMACHI KONTAKT:</b>
🏢 {contacts['buyer']}
📞 {contacts['phone']}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 <b>BOZOR NARXI SOLISHTIRMASI:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📈 Bozor narxi (1 {unit}): {market_price_per_unit:,.0f} so'm
📈 <b>Lot uchun bozor qiymati:</b> {total_market_value:,.0f} so'm
📉 Tender bozordan arzon: {((total_market_value - price)/total_market_value*100):.1f}%
{producers_text}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💰 <b>TO'LIQ XARAJATLAR HISOB-KITOBI:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧾 QQS (12%): {vat:,.0f} so'm
🏦 Komissiya (1.5%): {comm:,.0f} so'm
🔒 Kafolat (5%): {guar:,.0f} so'm
🤝 Vositachilik (2%): {broker:,.0f} so'm
🚚 Logistika (10%): {logistics:,.0f} so'm
💸 <b>JAMI XARAJAT:</b> {total_expenses:,.0f} so'm

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 <b>EKSPERT TAVSIYASI (MOLIYACHI):</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💵 <b>Maksimal taklif:</b> {max_bid:,.0f} so'm
🎯 <b>Kutilayotgan sof foyda:</b> {profit:,.0f} so'm
📊 <b>Foyda foizi:</b> {profit_percent:.1f}%

📋 <b>KERAKLI HUJJATLAR (684-QONUN):</b>
✅ ERI (Elektron raqamli imzo)
✅ YATT/Yuridik shaxs guvohnomasi
✅ Bank kafolati (zakalat: {guar:,.0f} so'm)
✅ Sifat sertifikati / Pasport
✅ Mahsulot kelib chiqish hujjati

⚖️ <b>684-SON QONUN TALABLARI:</b>
• Faqat haqiqiy hujjatlar topshiring
• Muddatni buzmaslik shart
• G'olib bo'lsangiz — shartnoma imzolash majburiy (5 kun)
• Buzgan holda — qora ro'yxat + jarima + zakalat musodara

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
    print(f"🤖 N1 EKSPERT BOT: {now_uz}")
    
    send_msg(f"🤖 <b>N1 EKSPERT TENDER BOT</b>\n🕐 {now_uz}\n💰 Byudjet: {MAX_BUDGET:,} so'm\n🔍 4 ta sayt tekshirilmoqda...")
    
    all_lots = []
    all_lots.extend(scrape_uzex())
    all_lots.extend(scrape_etender())
    all_lots.extend(scrape_eauksion())
    all_lots.extend(scrape_cooperation())
    
    unique_lots = {lot['id']: lot for lot in all_lots}.values()
    lots = list(unique_lots)
    
    print(f"\n📦 Jami: {len(lots)} ta lot")
    
    if not lots:
        send_msg(f"✅ <b>Tekshiruv tugadi</b>\n\n{MAX_BUDGET:,} so'mgacha lot topilmadi.\nByudjetni oshirishni yoki kalit so'zlarni o'zgartirishni tavsiya qilamiz.")
        return
    
    os.makedirs("data", exist_ok=True)
    with open("data/lots.json", "w", encoding="utf-8") as f:
        json.dump({"lots": lots, "last_updated": now_uz, "total_scanned": len(lots)}, f, ensure_ascii=False, indent=2)
    
    best = []
    for lot in lots:
        lot_type = detect_lot_type(lot["title_uz"].lower())
        if lot_type and lot_type in MARKET_DB:
            market_val = MARKET_DB[lot_type]["price_per_unit"] * lot["volume"]
        else:
            market_val = lot["price"] * 1.25
        profit_pct = ((market_val - lot["price"] - (lot["price"]*0.305)) / lot["price"] * 100) if lot["price"] > 0 else 0
        lot["profit_pct"] = profit_pct
        if profit_pct >= 5:
            best.append(lot)
    
    best.sort(key=lambda x: x["profit_pct"], reverse=True)
    
    if best:
        msg = f"🏆 <b>TOPILGAN FOYDALI LOTLAR ({len(best)} ta)</b>\n\n"
        for i, lot in enumerate(best[:5], 1):
            msg += f"{i}. <b>{lot['title_uz'][:50]}</b>\n   💰 {lot['price']:,.0f} so'm | 📊 Foyda: {lot['profit_pct']:.1f}%\n   🏢 {lot['source']}\n   🔗 <a href='{lot['url']}'>Batafsil</a>\n\n"
        msg += f"\n🕐 {now_uz} (Toshkent)"
        send_msg(msg)
        
        for lot in best[:2]:
            send_msg(format_expert_report(lot))
            time.sleep(3)
    else:
        send_msg("✅ Lotlar topildi, lekin foydali variantlar yo'q.")
    
    print("✅ BOT TUGATDI")

if __name__ == "__main__":
    main()
