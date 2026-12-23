import os
import requests
from bs4 import BeautifulSoup
import time
import random
import hashlib
from datetime import datetime

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")
MAX_BUDGET = int(os.getenv("MAX_BUDGET", "5000000"))
KEYWORDS = [kw.strip().lower() for kw in os.getenv("KEYWORDS", "").split(",")]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "uz-UZ,uz;q=0.9"
}

def safe_request(url):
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
                    "title": title,
                    "price": 0,
                    "url": url,
                    "source": "xarid.uzex.uz"
                })
    return lots

def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": ADMIN_ID,
        "text": text,
        "parse_mode": "HTML"
    }
    try:
        r = requests.post(url, data=data, timeout=10)
        print(f"[TELEGRAM] Javob: {r.status_code}")
    except Exception as e:
        print(f"[TELEGRAM] Xatolik: {e}")

def main():
    print(f"[{datetime.now()}] Tekshiruv boshlandi...")
    print(f"BOT_TOKEN topildi: {bool(BOT_TOKEN)}")
    print(f"ADMIN_ID topildi: {bool(ADMIN_ID)}")
    print(f"KEYWORDS: {KEYWORDS}")
    
    lots = fetch_xarid_uzex()
    print(f"Topilgan lotlar: {len(lots)}")
    
    if not lots:
        send_telegram_message(
            "🤖 <b>Bot test muvaffaqiyatli ishga tushdi!</b>\n\n"
            "✅ GitHub Actions ishlamoqda\n"
            "✅ Telegram ulanish to'g'ri\n"
            "⏳ Hozircha yangi lotlar topilmadi\n\n"
            "🔄 Keyingi tekshiruv 30 daqiqadan so'ng bo'ladi."
        )
        return
    
    for lot in lots[:5]:
        text = (
            f"🔔 <b>Yangi lot topildi!</b>\n\n"
            f"📦 <b>Nomi:</b> {lot['title']}\n"
            f"🏢 <b>Manba:</b> {lot['source']}\n"
            f"🔗 <a href='{lot['url']}'>Lotga o'tish</a>\n\n"
            f"⚠️ <i>684-qarorga muvofiq - yakuniy qaror ishtirokchida</i>"
        )
        send_telegram_message(text)
        time.sleep(2)
    
    print(f"[{datetime.now()}] Tekshiruv tugadi")

if __name__ == "__main__":
    main()
