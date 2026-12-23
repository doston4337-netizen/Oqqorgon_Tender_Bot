import os
import requests
from bs4 import BeautifulSoup
import time
from datetime import datetime

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")
KEYWORDS = [kw.strip().lower() for kw in os.getenv("KEYWORDS", "gips,sement,mebel").split(",")]

print("=" * 60)
print(f"🤖 BOT ISHGA TUSHDI: {datetime.now()}")
print(f"📝 Kalit so'zlar: {KEYWORDS}")
print("=" * 60)

def send_message(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {"chat_id": ADMIN_ID, "text": text, "parse_mode": "HTML"}
    try:
        r = requests.post(url, data=data, timeout=10)
        print(f"✅ Xabar: {r.status_code}")
        return True
    except Exception as e:
        print(f"❌ Xabar xatosi: {e}")
        return False

def check_xarid_uzex():
    print("\n🔍 Xarid.uzex.uz tekshirilmoqda...")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "uz-UZ,uz;q=0.9,en-US;q=0.8"
    }
    
    lots = []
    
    # 1-usul: Asosiy sahifa
    try:
        url = "https://xarid.uzex.uz/trade/plangraph"
        response = requests.get(url, headers=headers, timeout=20)
        print(f"📡 Sahifa 1 javobi: {response.status_code}")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Barcha matnlarni tekshirish
            all_text = soup.get_text().lower()
            print(f"📄 Sahifa hajmi: {len(all_text)} belgi")
            
            # Har bir kalit so'zni qidirish
            for kw in KEYWORDS:
                if kw in all_text:
                    print(f"✅ '{kw}' so'zi topildi!")
                    # Lotlarni qidirish
                    for tag in soup.find_all(['a', 'div', 'tr', 'td']):
                        text = tag.get_text(strip=True).lower()
                        if kw in text and len(text) > 10:
                            href = tag.get('href', '')
                            if href and ('/trade/' in href or '/lot/' in href or 'id=' in href):
                                full_url = href if href.startswith('http') else f"https://xarid.uzex.uz{href}"
                                lots.append({
                                    "title": tag.get_text(strip=True)[:100],
                                    "url": full_url
                                })
    except Exception as e:
        print(f"❌ Sahifa 1 xatosi: {e}")
    
    # 2-usul: API orqali (agar mavjud bo'lsa)
    try:
        api_url = "https://xarid.uzex.uz/api/trade/lots"
        response = requests.get(api_url, headers=headers, timeout=20)
        print(f"📡 API javobi: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"📦 API dan {len(data)} ta lot olindi")
    except Exception as e:
        print(f"ℹ️ API ishlamadi: {e}")
    
    # Takroriy lotlarni olib tashlash
    unique_lots = []
    seen_urls = set()
    for lot in lots:
        if lot['url'] not in seen_urls:
            unique_lots.append(lot)
            seen_urls.add(lot['url'])
    
    print(f"📦 Jami topildi: {len(unique_lots)} ta lot")
    return unique_lots[:10]

def main():
    # 1. Boshlash xabari
    test_msg = f"🤖 <b>Bot ishga tushdi!</b>\n\n🕐 Vaqt: {datetime.now().strftime('%H:%M:%S')}\n📝 Qidiruv: {', '.join(KEYWORDS)}\n\n⏳ Saytlar tekshirilmoqda..."
    send_message(test_msg)
    
    # 2. Lotlarni qidirish
    lots = check_xarid_uzex()
    
    # 3. Natija
    if lots:
        msg = f"🔔 <b>{len(lots)} ta lot topildi!</b>\n\n"
        for i, lot in enumerate(lots, 1):
            msg += f"{i}. <b>{lot['title'][:80]}</b>\n"
            msg += f"   🔗 <a href='{lot['url']}'>Batafsil</a>\n\n"
        
        msg += "⚠️ <i>684-qarorga muvofiq - hujjatlarni tekshiring!</i>"
        send_message(msg)
        print(f"✅ {len(lots)} ta lot yuborildi")
    else:
        msg = "✅ <b>Tekshiruv tugadi</b>\n\nHozircha yangi lotlar topilmadi.\n\n⏰ Keyingi tekshiruv 30 daqiqadan so'ng."
        send_message(msg)
        print("📭 Lotlar topilmadi")
    
    print("\n" + "=" * 60)
    print("✅ BOT ISHNI TUGATDI")
    print("=" * 60)

if __name__ == "__main__":
    main()
