
import os
import json
import requests
from bs4 import BeautifulSoup
import time
from datetime import datetime

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")
MAX_BUDGET = int(os.getenv("MAX_BUDGET", "100000000"))

KEYWORDS = ["gips", "sement", "mebel", "stol", "stul", "kompyuter", "noutbuk", "printer", "monitor", "shkaf",
            "гипс", "цемент", "мебель", "стол", "стул", "компьютер", "ноутбук", "принтер"]

VAT_RATE = 0.12
COMMISSION_RATE = 0.015
GUARANTEE_RATE = 0.05
LOGISTICS = 300000
BROKER_FEE = 0.02
PROFIT = 0.15

def send_msg(text):
    url = "https://api.telegram.org/bot" + BOT_TOKEN + "/sendMessage"
    data = {"chat_id": ADMIN_ID, "text": text, "parse_mode": "HTML"}
    r = requests.post(url, data=data, timeout=10)
    print("Telegram:", r.status_code)

def get_price(text):
    try:
        clean = text.replace(",", ".").replace(" ", "")
        return float(clean.split(".")[0])
    except:
        return 0

def calculate_rating(price, market_price):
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

def check_uzex():
    print("UzEx tekshirilmoqda...")
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get("https://uzex.uz/Trade/OffersSumNew", headers=headers, timeout=20)
    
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
        price = get_price(cells[5].get_text())
        
        if price <= 0 or price > MAX_BUDGET:
            continue
        
        location = cells[7].get_text(strip=True)[:100]
        date_text = cells[8].get_text(strip=True)[:50]
        lot_num = cells[0].get_text(strip=True)
        href = link.get("href", "")
        full_url = "https://uzex.uz" + href if href.startswith("/") else href
        
        market_price = price * 1.3
        rating = calculate_rating(price, market_price)
        
        lots.append({
            "id": lot_num,
            "title": title,
            "price": price,
            "market_price": market_price,
            "location": location,
            "date": date_text,
            "url": full_url,
            "rating": rating,
            "profit_percent": ((market_price - price) / price) * 100
        })
    
    return lots

def save_to_json(lots):
    """Lotlarni JSON faylga saqlash"""
    data = {
        "lots": lots,
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_scanned": len(lots)
    }
    
    with open("data/lots.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"✅ {len(lots)} ta lot saqlandi")

def send_best_lots(lots):
    """Faqat eng yaxshi lotlarni (4-5 yulduz) yuborish"""
    best_lots = [lot for lot in lots if lot["rating"] >= 4]
    best_lots.sort(key=lambda x: x["rating"], reverse=True)
    
    if not best_lots:
        send_msg("⚠️ Hozircha 4-5 yulduzli lotlar yo'q")
        return
    
    msg = f"🏆 <b>ENG YAXSHI LOTLAR ({len(best_lots)} ta)</b>\n\n"
    
    for i, lot in enumerate(best_lots[:5], 1):
        stars = "⭐" * lot["rating"]
        msg += f"{i}. {stars} <b>{lot['title'][:60]}</b>\n"
        msg += f"   💰 {lot['price']:,.0f} so'm\n"
        msg += f"   📈 Foyda: {lot['profit_percent']:.1f}%\n"
        msg += f"   📍 {lot['location'][:50]}\n"
        msg += f"   🔗 <a href='{lot['url']}'>Batafsil</a>\n\n"
    
    send_msg(msg)

def main():
    print("Bot ishga tushdi:", datetime.now())
    send_msg("🤖 <b>Bot ishga tushdi!</b>\n\n⏳ Lotlar tekshirilmoqda...")
    
    lots = check_uzex()
    print(f"Jami: {len(lots)} ta lot topildi")
    
    if not lots:
        send_msg("✅ Lotlar topilmadi. 30 daqiqadan keyin qayta tekshiraman.")
        return
    
    # JSON ga saqlash
    save_to_json(lots)
    
    # Eng yaxshi lotlarni yuborish
    send_best_lots(lots)
    
    print("Bot tugadi!")

if __name__ == "__main__":
    main()
