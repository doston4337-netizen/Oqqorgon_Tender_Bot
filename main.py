import os
import requests
from bs4 import BeautifulSoup
import time
from datetime import datetime

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")
MAX_BUDGET = int(os.getenv("MAX_BUDGET", "5000000"))

KEYWORDS = ["gips", "sement", "mebel", "stol", "stul", "kompyuter", "noutbuk", "printer", "гипс", "цемент", "мебель", "стол", "стул", "компьютер", "ноутбук", "принтер"]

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
    print("Telegram javob:", r.status_code)

def get_price(text):
    try:
        clean = text.replace(",", ".").replace(" ", "")
        return float(clean.split(".")[0])
    except:
        return 0

def check_uzex():
    print("UzEx tekshirilmoqda...")
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get("https://uzex.uz/Trade/OffersSumNew", headers=headers, timeout=20)
    print("Sayt javobi:", r.status_code)
    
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
        
        if not any(kw in title_lower for kw in KEYWORDS):
            continue
        
        price = get_price(cells[5].get_text())
        location = cells[7].get_text(strip=True)[:100]
        date_text = cells[8].get_text(strip=True)[:50]
        lot_num = cells[0].get_text(strip=True)
        href = link.get("href", "")
        full_url = "https://uzex.uz" + href if href.startswith("/") else href
        
        lots.append({
            "num": lot_num,
            "title": title,
            "price": price,
            "location": location,
            "date": date_text,
            "url": full_url
        })
        print("Topildi:", title[:50])
    
    return lots[:5]

def calc_expenses(price):
    vat = price * VAT_RATE
    commission = price * COMMISSION_RATE
    guarantee = price * GUARANTEE_RATE
    broker = price * BROKER_FEE
    total = vat + commission + broker + LOGISTICS
    return vat, commission, guarantee, broker, total

def main():
    print("Bot ishga tushdi:", datetime.now())
    send_msg("Bot ishga tushdi! Tekshirilmoqda...")
    
    lots = check_uzex()
    print("Jami:", len(lots), "ta lot")
    
    if not lots:
        send_msg("Lotlar topilmadi. 30 daqiqadan keyin qayta tekshiraman.")
        return
    
    for lot in lots:
        price = lot["price"]
        if price <= 0:
            continue
        
        vat, comm, guar, broker, total = calc_expenses(price)
        market = price * 1.3
        max_bid = market - total - (market * PROFIT)
        profit_amount = market - max_bid - total
        
        if max_bid > price and max_bid <= MAX_BUDGET:
            rec = "KIRISH TAVSIYA QILINADI"
            emoji = "GREEN"
        else:
            rec = "EHTIYOT BOLING"
            emoji = "YELLOW"
        
        msg = (
            "LOT TOPILDI!\n\n"
            "Lot raqami: " + lot["num"] + "\n"
            "Nomi: " + lot["title"][:100] + "\n"
            "Narx: " + "{:,.0f}".format(price) + " som\n"
            "Manzil: " + lot["location"] + "\n"
            "Sana: " + lot["date"] + "\n\n"
            "XARAJATLAR:\n"
            "QQS (12%): " + "{:,.0f}".format(vat) + "\n"
            "Komissiya (1.5%): " + "{:,.0f}".format(comm) + "\n"
            "Kafolat (5%): " + "{:,.0f}".format(guar) + "\n"
            "Vositachilik (2%): " + "{:,.0f}".format(broker) + "\n"
            "Logistika: " + "{:,.0f}".format(LOGISTICS) + "\n"
            "JAMI: " + "{:,.0f}".format(total) + "\n\n"
            "Bozor narxi: " + "{:,.0f}".format(market) + "\n"
            "Maksimal taklif: " + "{:,.0f}".format(max_bid) + "\n"
            "Sof foyda: " + "{:,.0f}".format(profit_amount) + "\n\n"
            "Tavsiya: " + rec + "\n\n"
            "Link: " + lot["url"] + "\n\n"
            "684-qonun: faqat haqiqiy hujjatlar!"
        )
        
        send_msg(msg)
        time.sleep(2)
    
    print("Bot tugadi!")

if __name__ == "__main__":
    main()
