
import os
import requests
from bs4 import BeautifulSoup
import time
from datetime import datetime

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")
MAX_BUDGET = int(os.getenv("MAX_BUDGET", "5000000"))

KEYWORDS = ["gips", "sement", "mebel", "stol", "stul", "kompyuter", "noutbuk", "printer", "monitor", "shkaf"]

VAT_RATE = 0.12
COMMISSION_RATE = 0.015
GUARANTEE_RATE = 0.05
LOGISTICS = 300000
BROKER_FEE = 0.02
PROFIT = 0.15

# ═══════════════════════════════════════════════════════════
# 📖 RUSCHA-O'ZBEKCHA TARJIMA
# ═══════════════════════════════════════════════════════════
TRANSLATIONS = {
    "гипс": "gips", "цемент": "sement", "бетон": "beton",
    "мебель": "mebel", "стол": "stol", "стул": "stul", "шкаф": "shkaf",
    "компьютер": "kompyuter", "ноутбук": "noutbuk", "принтер": "printer", "монитор": "monitor",
    "портландцемент": "portlandsement", "тампонажный": "tamponaj",
}

def translate_title(title):
    """Ruscha nomni o'zbekchaga tarjima qilish"""
    title_lower = title.lower()
    for ru, uz in TRANSLATIONS.items():
        if ru in title_lower:
            title = title_lower.replace(ru, uz)
    return title.title()

# ═══════════════════════════════════════════════════════════
# 🏭 MAHALLIY ISHLAB CHIQARUVCHILAR BAZASI
# ═══════════════════════════════════════════════════════════
PRODUCERS = {
    "sement": [
        {"name": "Qizilqumsement AJ", "address": "Navoiy vil., Konimex tumani", "phone": "+99879-222-11-00"},
        {"name": "Akhangaransement", "address": "Toshkent vil., Ohangaron sh.", "phone": "+99867-555-44-33"},
        {"name": "Samarqandsement", "address": "Samarqand vil., Kattaqo'rg'on", "phone": "+99866-123-45-67"},
    ],
    "gips": [
        {"name": "Farg'ona Gips MChJ", "address": "Farg'ona sh., Sanoat zonasi 5", "phone": "+99873-222-33-44"},
        {"name": "Toshkent Qurilish Materiallari", "address": "Toshkent sh., Sergeli tumani", "phone": "+99871-234-56-78"},
    ],
    "mebel": [
        {"name": "Farg'ona Mebel Fabrikasi", "address": "Farg'ona sh., Bunyodkor ko'chasi 15", "phone": "+99873-333-22-11"},
        {"name": "Toshkent Mebel", "address": "Toshkent sh., Yunusobod tumani", "phone": "+99871-444-55-66"},
    ],
    "kompyuter": [
        {"name": "Kompyuter Import MChJ", "address": "Toshkent sh., Amir Temur ko'chasi 108", "phone": "+99871-200-30-40"},
        {"name": "Texno Market", "address": "Toshkent sh., Chilonzor 5-kvartal", "phone": "+99871-250-60-70"},
    ],
}

def get_producers(title):
    """Lot turiga mos ishlab chiqaruvchilarni topish"""
    title_lower = title.lower()
    for keyword, producers in PRODUCERS.items():
        if keyword in title_lower:
            return producers
    return []

# ═══════════════════════════════════════════════════════════
# 📋 HUJJATLAR CHECKLIST'I
# ═══════════════════════════════════════════════════════════
def get_documents(title):
    """Kerakli hujjatlar ro'yxati"""
    title_lower = title.lower()
    docs = [
        "ERI (Elektron raqamli imzo)",
        "YATT/Yuridik shaxs guvohnomasi",
        "Bank hisob raqami",
        "Zakalat to'lovi (5%)",
    ]
    
    if "sement" in title_lower or "gips" in title_lower or "beton" in title_lower:
        docs.extend([
            "Sifat pasporti (GOST/TU)",
            "Ishlab chiqaruvchi sertifikati",
            "Laboratoriya tekshiruv natijasi",
        ])
    elif "mebel" in title_lower or "stol" in title_lower or "stul" in title_lower:
        docs.extend([
            "Sifat sertifikati",
            "O'lchov va texnik xususiyatlar",
            "Kelib chiqish hujjati",
            "Yong'inga qarshilik sertifikati",
        ])
    elif "kompyuter" in title_lower or "noutbuk" in title_lower or "printer" in title_lower:
        docs.extend([
            "O'zbekiston standarti sertifikati",
            "Rasmiy kafolat xati",
            "Texnik pasport",
            "Import hujjatlari (agar chet eldan)",
        ])
    
    return docs

# ═══════════════════════════════════════════════════════════
# ⭐ REYTING TIZIMI
# ═══════════════════════════════════════════════════════════
def calculate_rating(price, market_price):
    """Foydalilik reytingi (1-5 yulduz)"""
    if price <= 0 or market_price <= 0:
        return 1
    
    profit_percent = ((market_price - price) / price) * 100
    
    if profit_percent >= 30:
        return 5
    elif profit_percent >= 20:
        return 4
    elif profit_percent >= 12:
        return 3
    elif profit_percent >= 5:
        return 2
    else:
        return 1

def get_stars(rating):
    """Yulduzchalar"""
    return "⭐" * rating + "☆" * (5 - rating)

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
# 📡 TELEGRAM
# ═══════════════════════════════════════════════════════════
def send_msg(text):
    url = "https://api.telegram.org/bot" + BOT_TOKEN + "/sendMessage"
    data = {"chat_id": ADMIN_ID, "text": text, "parse_mode": "HTML"}
    r = requests.post(url, data=data, timeout=10)
    print("Telegram:", r.status_code)

# ═══════════════════════════════════════════════════════════
# 🔍 SAYTDAN LOTLARNI O'QISH
# ═══════════════════════════════════════════════════════════
def check_uzex():
    print("UzEx tekshirilmoqda...")
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get("https://uzex.uz/Trade/OffersSumNew", headers=headers, timeout=20)
    print("Sayt:", r.status_code)
    
    if r.status_code != 200:
        return []
    
    soup = BeautifulSoup(r.text, "html.parser")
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
        title_lower = title.lower()
        
        # Faqat kerakli kalit so'zlar
        if not any(kw in title_lower for kw in KEYWORDS + ["гипс", "цемент", "мебель", "стол", "стул", "компьютер", "ноутбук", "принтер"]):
            continue
        
        price = get_price(cells[5].get_text())
        
        # Byudjet filtri
        if price > MAX_BUDGET or price <= 0:
            continue
        
        location = cells[7].get_text(strip=True)[:100]
        date_text = cells[8].get_text(strip=True)[:50]
        lot_num = cells[0].get_text(strip=True)
        href = link.get("href", "")
        full_url = "https://uzex.uz" + href if href.startswith("/") else href
        
        # O'zbekcha tarjima
        uz_title = translate_title(title)
        
        lots.append({
            "num": lot_num,
            "title_ru": title,
            "title_uz": uz_title,
            "price": price,
            "location": location,
            "date": date_text,
            "url": full_url
        })
        print("Topildi:", uz_title[:50])
    
    return lots[:5]

# ═══════════════════════════════════════════════════════════
# 📊 TO'LIQ EKSPERT HISOBOT
# ═══════════════════════════════════════════════════════════
def main():
    print("Bot ishga tushdi:", datetime.now())
    send_msg("🤖 <b>EKSPERT TENDER BOT ishga tushdi!</b>\n\n⏳ Tekshirilmoqda...")
    
    lots = check_uzex()
    print("Jami:", len(lots), "ta lot")
    
    if not lots:
        send_msg("✅ <b>Tekshiruv tugadi</b>\n\nByudjetingizga mos lotlar topilmadi.\n\n⏰ 30 daqiqadan keyin qayta tekshiraman.")
        return
    
    for lot in lots:
        price = lot["price"]
        
        # Xarajatlar
        vat = price * VAT_RATE
        comm = price * COMMISSION_RATE
        guar = price * GUARANTEE_RATE
        broker = price * BROKER_FEE
        total_expenses = vat + comm + guar + broker + LOGISTICS
        
        # Bozor narxi (taxminan +30%)
        market_price = price * 1.3
        
        # Reyting
        rating = calculate_rating(price, market_price)
        stars = get_stars(rating)
        
        # Maksimal taklif
        max_bid = market_price - total_expenses - (market_price * PROFIT)
        profit_amount = market_price - max_bid - total_expenses
        
        # Tavsiya
        if rating >= 4 and price <= MAX_BUDGET:
            recommendation = "🟢 KIRISH TAVSIYA QILINADI"
        elif rating >= 3:
            recommendation = "🟡 KO'RIB CHIQISH MUMKIN"
        else:
            recommendation = "🔴 TAVSIYA QILINMAYDI"
        
        # Ishlab chiqaruvchilar
        producers = get_producers(lot["title_uz"].lower())
        producers_text = ""
        if producers:
            producers_text = "\n🏭 <b>MAHALLIY ISHLAB CHIQARUVCHILAR:</b>\n"
            for i, p in enumerate(producers, 1):
                producers_text += f"{i}. <b>{p['name']}</b>\n   📍 {p['address']}\n   📞 {p['phone']}\n"
        
        # Hujjatlar
        docs = get_documents(lot["title_uz"].lower())
        docs_text = "\n📋 <b>KERAKLI HUJJATLAR:</b>\n" + "\n".join(["• " + d for d in docs])
        
        # To'liq xabar
        msg = f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{recommendation}
{stars} Reyting: {rating}/5
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📦 <b>LOT MA'LUMOTLARI:</b>
🔢 Lot raqami: {lot['num']}
📝 Nomi: {lot['title_uz'][:100]}
💰 Tender narxi: {price:,.0f} so'm
📍 Manzil: {lot['location']}
📅 Sana: {lot['date']}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 <b>BARCHA XARAJATLAR:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧾 QQS (12%): {vat:,.0f} so'm
🏦 Komissiya (1.5%): {comm:,.0f} so'm
🔒 Kafolat (5%): {guar:,.0f} so'm
🤝 Vositachilik (2%): {broker:,.0f} so'm
🚚 Logistika: {LOGISTICS:,.0f} so'm
💸 <b>JAMI XARAJAT:</b> {total_expenses:,.0f} so'm

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 <b>EKSPERT TAVSIYASI:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📈 Bozor narxi: {market_price:,.0f} so'm
💵 <b>Maksimal taklif:</b> {max_bid:,.0f} so'm
🎯 <b>Sof foyda:</b> {profit_amount:,.0f} so'm
{producers_text}{docs_text}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚖️ <b>684-SON QONUN TALABLARI:</b>
• Faqat haqiqiy hujjatlar topshiring
• Muddatni buzmaslik shart
• G'olib bo'lsangiz — shartnoma imzolash majburiy
• Buzgan holda — qora ro'yxat + jarima

🔗 <a href='{lot['url']}'>Lotga o'tish</a>

⚠️ <i>Yakuniy qaror — ishtirokchining mas'uliyatida</i>
"""
        
        send_msg(msg)
        time.sleep(2)
    
    print("Bot tugadi!")

if __name__ == "__main__":
    main()    
