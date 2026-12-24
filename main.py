import os
import requests
from bs4 import BeautifulSoup
import time
from datetime import datetime, timedelta, timezone

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")
UZBEK_TZ = timezone(timedelta(hours=5))

def send_msg(text):
    url = "https://api.telegram.org/bot" + BOT_TOKEN + "/sendMessage"
    data = {"chat_id": ADMIN_ID, "text": text, "parse_mode": "HTML"}
    try:
        requests.post(url, data=data, timeout=15)
    except: pass

def get_price(text):
    try:
        clean = text.replace(",", ".").replace(" ", "")
        return float(clean.split(".")[0])
    except: return 0

def translate_title(title):
    translations = {
        "гипс": "gips", "цемент": "sement", "мебель": "mebel",
        "стол": "stol", "стул": "stul", "компьютер": "kompyuter",
        "ао ": "AJ ", "ооо ": "MChJ ", "г.": "sh."
    }
    result = title.lower()
    for ru, uz in translations.items():
        result = result.replace(ru, uz)
    return result.title()

def main():
    now_uz = datetime.now(UZBEK_TZ).strftime("%Y-%m-%d %H:%M:%S")
    print(f"🧪 TEST: {now_uz}")
    
    send_msg(f"🧪 <b>TEST REJIMI</b>\n🕐 {now_uz}\n📊 Barcha lotlar ko'rsatilmoqda...")
    
    # UzEx dan barcha lotlarni o'qish (FILTR YO'Q)
    print("🔍 UzEx tekshirilmoqda...")
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get("https://uzex.uz/Trade/OffersSumNew", headers=headers, timeout=20)
    
    if r.status_code != 200:
        send_msg("❌ Saytga ulanib bo'lmadi")
        return
    
    soup = BeautifulSoup(r.text, "html.parser")
    table = soup.find("table")
    
    if not table:
        send_msg("❌ Jadval topilmadi")
        return
    
    lots = []
    for row in table.find_all("tr")[1:]:
        cells = row.find_all("td")
        if len(cells) < 8: continue
        link = cells[1].find("a")
        if not link: continue
        
        title = link.get_text(strip=True)
        price = get_price(cells[5].get_text())
        
        if price <= 0: continue
        
        location = cells[7].get_text(strip=True)[:80]
        date_text = cells[8].get_text(strip=True)[:50]
        lot_num = cells[0].get_text(strip=True)
        href = link.get("href", "")
        full_url = "https://uzex.uz" + href if href.startswith("/") else href
        
        lots.append({
            "id": lot_num,
            "title": translate_title(title),
            "price": price,
            "location": location,
            "date": date_text,
            "url": full_url
        })
    
    print(f"✅ {len(lots)} ta lot topildi")
    
    if not lots:
        send_msg("⚠️ Hozircha lotlar yo'q")
        return
    
    # Barcha lotlarni yuborish (15 ta)
    msg = f"📊 <b>SAYTDAGI LOTLAR ({len(lots)} ta):</b>\n\n"
    
    for i, lot in enumerate(lots[:15], 1):
        msg += f"{i}. <b>{lot['title'][:50]}</b>\n"
        msg += f"   💰 {lot['price']:,.0f} so'm\n"
        msg += f"   📍 {lot['location'][:40]}\n"
        msg += f"   🔗 <a href='{lot['url']}'>Batafsil</a>\n\n"
    
    msg += f"\n🕐 {now_uz} (Toshkent)"
    send_msg(msg)
    
    print("✅ Test tugadi!")

if __name__ == "__main__":
    main()
