import feedparser
import requests
import json
import os

# 改為從 GitHub Secrets 安全讀取
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

RSS_URL = "https://feeds.bbci.co.uk/sport/football/rss.xml"

# 你剛才跑過發現有些比賽戰報也被抓進來了，如果只想看純轉會，可以把球隊名字先拿掉
KEYWORDS = [
    "transfer", "signs", "signed", "signing", "deal", "bid", 
    "agree", "agreed", "loan", "swap", "contract", "fee", "gossip", "eye"
]

HISTORY_FILE = "sent_transfers.json"

def load_sent():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()

def save_sent(sent_set):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(list(sent_set), f, ensure_ascii=False, indent=2)

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": False
    }
    response = requests.post(url, data=payload)
    return response.json().get("ok", False)

def check_transfers():
    feed = feedparser.parse(RSS_URL)
    sent = load_sent()
    new_count = 0

    for entry in feed.entries[:20]:
        link = entry.link
        title = entry.title

        if link in sent:
            continue

        if any(kw.lower() in title.lower() for kw in KEYWORDS):
            msg = f"🚨 <b>英超轉會快訊</b>\n\n{title}\n\n🔗 <a href='{link}'>閱讀原文</a>"
            if send_telegram(msg):
                print(f"已發送：{title}")
                sent.add(link)
                new_count += 1

    save_sent(sent)
    print(f"檢查完成，共發送 {new_count} 則新消息。")

if __name__ == "__main__":
    check_transfers()
