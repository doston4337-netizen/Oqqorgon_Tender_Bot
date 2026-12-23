import asyncio
import os
import requests
from bs4 import BeautifulSoup
import time
import random
import hashlib
import sqlite3
from datetime import datetime

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
MAX_BUDGET = int(os.getenv("MAX_BUDGET", 5000000))
KEYWORDS = [kw.strip().lower() for kw in os.getenv("KEYWORDS", "").split(",")]

COMMISSION_RATE = 0.015
VAT_RATE = 0.12
GUARANTEE_RATE = 0.05

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "uz-UZ,uz;q=0.9"
}

def init_db():
    conn = sqlite3.connect("lots_history.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS seen_lots (
            lot_id TEXT PRIMARY KEY,
            title TEXT,
            price REAL,
            url TEXT,
            seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def is_lot_seen(lot_id: str) -> bool:
    conn = sqlite3.connect("lots_history.db")
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM seen_lots WHERE lot_id = ?", (lot_id,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def mark_lot_seen(lot_id: str, title: str, price: float, url: str):
    conn = sqlite3.connect("lots_history.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR IGNORE INTO seen_lots (lot_id, title, price, url) VALUES (?, ?, ?, ?)",
        (lot_id, title, price, url)
    )
    conn.commit()
    conn.close()

def make_lot_id(text: str) -> str:
    return hashlib.md5(text.encode()).hexdigest()

def safe_request(url: str):
    time.sleep(random.uniform(2.0, 5.0))
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        return resp.text
    except Exception as e:
        print(f"[SCRAPER] Xatolik {url}: {e}")
        return None

def fetch_xarid_uzex():
    lots = []
    html = safe_request("https://xarid.uzex.uz/trade/plangraph")
    if not html:
        return lots
    
    soup = BeautifulSoup(html, 'html.parser')
    for row in soup.find_all('tr'):
        text = row.get_text(" ", strip=True).lower()
        if any(kw in text for kw in KEYWORDS):
            link = row.find('a')
            if link and link.get('href'):
                title = link.get_text(strip=True)
                url = link['href']
                if not url.startswith('http'):
                    url = "https://xarid.uzex.uz" + url
                lots.append({
                    "id": make_lot_id(url),
                    "title": title,
                    "price": 0,
                    "url": url,
                    "source": "xarid.uzex.uz"
                })
    return lots

def analyze_lot(lot: dict) -> dict:
    price = lot.get("price", 0)
    
    if price <= 0 or price > MAX_BUDGET:
        return {
            "recommendation": "❌ BYUDJETGA MOS EMAS",
            "max_bid": 0,
            "profit": 0,
            "details": f"Narx ({price:,.0f} so'm) byudjetdan tashqarida"
        }
    
    guarantee = price * GUARANTEE_RATE
    commission = price * COMMISSION_RATE
    vat = price * VAT_RATE
    logistics = 300000
    
    total_cost = guarantee + commission + vat + logistics
    market_price = price * 1.3
    max_bid = market_price - total_cost - (market_price * 0.15)
    
    return {
        "recommendation": "✅ ISHTIROK ETISH TAVSIYA QILINADI" if max_bid > price else "⚠️ EHTIYOT KOR",
        "guarantee": guarantee,
        "commission": commission,
        "vat": vat,
        "logistics": logistics,
        "total_cost": total_cost,
        "max_bid": max_bid,
        "profit": market_price - max_bid - total_cost,
        "details": f"Kafolat: {guarantee:,.0f} | QQS: {vat:,.0f} | Komissiya: {commission:,.0f}"
    }

def send_telegram_message(text: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": ADMIN_ID,
        "text": text,
        "parse_mode": "HTML"
    }
    try:
        requests.post(url, data=data, timeout=10)
    except Exception as e:
        print(f"[TELEGRAM] Xatolik: {e}")

async def check_lots():
    print(f"[{datetime.now()}] Tekshiruv boshlandi...")
    
    init_db()
    lots = fetch_xarid_uzex()
    
    new_lots_count = 0
    for lot in lots:
        if is_lot_seen(lot["id"]):
            continue
        
        analysis = analyze_lot(lot)
        
        text = (
            f"🔔 <b>Yangi lot topildi!</b>\n\n"
            f"📦 <b>Nomi:</b> {lot['title']}\n"
            f"🏢 <b>Manba:</b> {lot['source']}\n"
            f"💰 <b>Boshlang'ich narx:</b> {lot['price']:,.0f} so'm\n\n"
            f"📊 <b>Tahlil:</b>\n{analysis['details']}\n\n"
            f"{analysis['recommendation']}\n"
            f"💵 <b>Maksimal taklif:</b> {analysis['max_bid']:,.0f} so'm\n"
            f"📈 <b>Sof foyda:</b> {analysis['profit']:,.0f} so'm\n\n"
            f"🔗 <a href='{lot['url']}'>Lotga o'tish</a>\n\n"
            f"⚠️ <i>Diqqat: Yakuniy qaror va hujjatlarni tekshirish "
            f"ishtirokchining mas'uliyatidadir (684-qaror)</i>"
        )
        
        send_telegram_message(text)
        mark_lot_seen(lot["id"], lot["title"], lot["price"], lot["url"])
        new_lots_count += 1
        time.sleep(2)
    
    print(f"[{datetime.now()}] Tekshiruv tugadi. Yangi lotlar: {new_lots_count}")

if __name__ == "__main__":
    asyncio.run(check_lots())
