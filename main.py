import os
import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")
KEYWORDS = [kw.strip().lower() for kw in os.getenv("KEYWORDS", "gips,sement,mebel").split(",")]
MAX_BUDGET = int(os.getenv("MAX_BUDGET", "5000000"))

# Xarajat stavkalari
VAT_RATE = 0.12              # QQS 12%
COMMISSION_RATE = 0.015      # Platforma komissiyasi 1.5%
GUARANTEE_RATE = 0.05        # Kafolat puli 5%
LOGISTICS_COST = 300000      # Logistika (o'rtacha)
BROKER_FEE_RATE = 0.02       # Vositachilik haqi 2% (2027-yildan)
PROFIT_MARGIN = 0.15         # Sof foyda 15%

print("=" * 60)
print(f"🤖 BOT ISHGA TUSHDI: {datetime.now()}")
print(f"📝 Kalit so'zlar: {KEYWORDS}")
print(f"💰 Maksimal byudjet: {MAX_BUDGET:,} so'm")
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

def extract_price(text):
    """Matndan narxni ajratib olish"""
    # Raqamlarni topish (masalan: 1 000 000 yoki 1000000)
    numbers = re.findall(r'[\d\s]+', text)
    for num in numbers:
        clean = num.replace(' ', '').replace(',', '')
        if clean.isdigit() and 100000 < int(clean) < 100000000:
            return int(clean)
    return 0

def calculate_financials(price):
    """To'liq moliyaviy hisob-kitob"""
    if price <= 0:
        return None
    
    # Xarajatlar
    vat = price * VAT_RATE                    # QQS
    commission = price * COMMISSION_RATE      # Komissiya
    guarantee = price * GUARANTEE_RATE        # Kafolat
    broker_fee = price * BROKER_FEE_RATE      # Vositachilik
    logistics = LOGISTICS_COST                # Logistika
    
    total_expenses = vat + commission + broker_fee + logistics
    
    # Bozor narxi (taxminan +30%)
    market_price = price * 1.3
    
    # Maksimal taklif (15% foyda qolishi uchun)
    max_bid = market_price - total_expenses - (market_price * PROFIT_MARGIN)
    
    # Sof foyda
    profit = market_price - max_bid - total_expenses
    
    # Tavsiya
    if max_bid > price and max_bid <= MAX_BUDGET:
        recommendation = "✅ KIRISH TAVSIYA QILINADI"
        emoji = "🟢"
    elif max_bid > MAX_BUDGET:
        recommendation = "❌ BYUDJETDAN OSHADI"
        emoji = "🔴"
    else:
        recommendation = "⚠️ EHTIYOT BO'LING"
        emoji = "🟡"
    
    return {
        "price": price,
        "vat": vat,
        "commission": commission,
        "guarantee": guarantee,
        "broker_fee": broker_fee,
        "logistics": logistics,
        "total_expenses": total_expenses,
        "market_price": market_price,
        "max_bid": max_bid,
        "profit": profit,
        "recommendation": recommendation,
        "emoji": emoji
    }

def format_lot_message(lot, financials):
    """Lot haqida to'liq xabar"""
    msg = f"""
{financials['emoji']} <b>{financials['recommendation']}</b>

📦 <b>Nomi:</b> {lot['title'][:80]}
💰 <b>Boshlang'ich narx:</b> {lot['price']:,} so'm

━━━━━━━━━━━━━━━━━━━━
📊 <b>XARAJATLAR TAHLILI:</b>
━━━━━━━━━━━━━━━━━━━━

🧾 <b>QQS (12%):</b> {financials['vat']:,.0f} so'm
🏦 <b>Komissiya (1.5%):</b> {financials['commission']:,.0f} so'm
🔒 <b>Kafolat (5%):</b> {financials['guarantee']:,.0f} so'm
🤝 <b>Vositachilik (2%):</b> {financials['broker_fee']:,.0f} so'm
🚚 <b>Logistika:</b> {financials['logistics']:,.0f} so'm

💸 <b>JAMI XARAJAT:</b> {financials['total_expenses']:,.0f} so'm

━━━━━━━━━━━━━━━━━━━━
💡 <b>TAVSIYA:</b>
━━━━━━━━━━━━━━━━━━━━

📈 <b>Bozor narxi (taxminiy):</b> {financials['market_price']:,.0f} so'm
💵 <b>Maksimal taklif:</b> {financials['max_bid']:,.0f} so'm
🎯 <b>Sof foyda:</b> {financials['profit']:,.0f} so'm

━━━━━━━━━━━━━━━━━━━━

🔗 <a href='{lot['url']}'>Lotga o'tish</a>

⚠️ <i>684-qarorga muvofiq - yakuniy qaror ishtirokchida!</i>
<i>Hujjatlarni tekshiring: ERI, sertifikat, bank kafolati</i>
"""
    return msg

def check_xarid_uzex():
    print("\n🔍 Xarid.uzex.uz tekshirilmoqda...")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept-Language": "uz-UZ,uz;q=0.9"
    }
    
    lots = []
    
    try:
        url = "https://xarid.uzex.uz/trade/plangraph"
        response = requests.get(url, headers=headers, timeout=20)
        print(f"📡 Sayt javobi: {response.status_code}")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            for tag in soup.find_all(['a', 'div', 'tr', 'td']):
                text = tag.get_text(strip=True).lower()
                if any(kw in text for kw in KEYWORDS):
                    href = tag.get('href', '')
                    if href and ('/trade/' in href or '/lot/' in href):
                        full_url = href if href.startswith('http') else f"https://xarid.uzex.uz{href}"
                        price = extract_price(tag.get_text())
                        
                        lots.append({
                            "title": tag.get_text(strip=True)[:100],
                            "url": full_url,
                            "price": price
                        })
    except Exception as e:
        print(f"❌ Xatolik: {e}")
    
    # Takroriy lotlarni olib tashlash
    unique_lots = []
    seen_urls = set()
    for lot in lots:
        if lot['url'] not in seen_urls:
            unique_lots.append(lot)
            seen_urls.add(lot['url'])
    
    print(f"📦 Topildi: {len(unique_lots)} ta lot")
    return unique_lots[:5]

def main():
    # 1. Boshlash xabari
    test_msg = f"🤖 <b>Bot ishga tushdi!</b>\n\n🕐 Vaqt: {datetime.now().strftime('%H:%M:%S')}\n📝 Qidiruv: {', '.join(KEYWORDS)}\n💰 Byudjet: {MAX_BUDGET:,} so'm\n\n⏳ Saytlar tekshirilmoqda..."
    send_message(test_msg)
    
    # 2. Lotlarni qidirish
    lots = check_xarid_uzex()
    
    # 3. Har bir lot uchun moliyaviy tahlil
    if lots:
        for lot in lots:
            financials = calculate_financials(lot['price'])
            
            if financials:
                msg = format_lot_message(lot, financials)
                send_message(msg)
                print(f"✅ Lot yuborildi: {lot['title'][:50]}")
                time.sleep(2)  # Xabarlar orasida kutish
    else:
        msg = "✅ <b>Tekshiruv tugadi</b>\n\nHozircha yangi lotlar topilmadi.\n\n⏰ Keyingi tekshiruv 30 daqiqadan so'ng."
        send_message(msg)
        print("📭 Lotlar topilmadi")
    
    print("\n" + "=" * 60)
    print("✅ BOT ISHNI TUGATDI")
    print("=" * 60)

if __name__ == "__main__":
    import time
    main()
