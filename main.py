
import os
import requests

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")

print("TEST BOSHLANDI")
print(f"Token uzunligi: {len(BOT_TOKEN) if BOT_TOKEN else 0}")
print(f"Admin ID: {ADMIN_ID}")

url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
data = {
    "chat_id": ADMIN_ID,
    "text": "🚀 TEST XABAR - Bot ishlayapti!"
}

r = requests.post(url, data=data)
print(f"JAVOB: {r.text}")
