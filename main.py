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
    """Telegram ga xabar yuborish"""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": ADMIN_ID,
        "text": text,
        "parse_mode": "HTML"
    }
    try:
        r = requests.post(url, data=data, timeout=10)
        print(f"✅ Xabar yuborildi: {r.status_code}")
        return True
    except Exception as e:
        print(f"❌ Xabar xatosi: {e}")
        return False

def check_xarid_uzex():
    """Xarid.uzex.uz saytidan lotlarni qidirish"""
    print("\n🔍 Xarid.uzex.uz tekshirilmoqda...")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept-Language": "uz-UZ,uz;q=0.9"
    }
    
    try:
        # Asosiy sahifani o'qish
        url = "https://xarid.uzex.uz/trade/plangraph"
        response = requests.get(url, headers=headers, timeout=20)
        print(f"📡 Sayt javobi: {response.status_code}")
        
        if response.status_code != 200:
            print("⚠️ Sayt javob bermadi")
            return []
        
        soup = BeautifulSoup(response.text, 'html.parser')
        lots = []
        
        # Barcha linklarni tekshirish
        for link in soup.find_all('a', href=True):
            text = link.get_text(strip=True).lower()
            href = link['href']
            
            # Kalit so'zlarni qidirish
            if any(kw in text for kw in KEYWORDS):
                if '/trade/' in href or '/lot/' in href:
                    full_url = href if href.startswith('http') else f"https://xarid.uzex.uz{href}"
                    lots.append({
                        "title": link.get_text(strip=True),
                        "url": full_url
                    })
        
        print(f"📦 Topildi: {len(lots)} ta lot")
        return lots[:5]  # Faqat birinchi 5 tasi
        
    except Exception as e:
        print(f"❌ Xatolik: {e}")
        return []

def main():
    # 1. Test xabar yuborish
    test_msg = f"🤖 <b>Bot ishga tushdi!</b>\n\n🕐 Vaqt: {datetime.now().strftime('%H:%M')}\n📝 Qidiruv: {', '.join(KEYWORDS)}\n\n⏳ Saytlar tekshirilmoqda..."
    send_message(test_msg)
    
    # 2. Lotlarni qidirish
    lots = check_xarid_uzex()
    
    # 3. Natijani yuborish
    if lots:
        msg = "🔔 <b>Yangi lotlar topildi!</b>\n\n"
        for i, lot in enumerate(lots, 1):
            msg += f"{i}. <b>{lot['title']}</b>\n"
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
