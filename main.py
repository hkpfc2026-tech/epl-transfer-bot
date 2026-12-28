import feedparser
import requests
import json
import os
import re

# 從 GitHub Secrets 安全讀取
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

# 資料來源：BBC 足球總站 + The Guardian + Sky Sports 轉會中心
RSS_FEEDS = [
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/football/rss.xml"),
    ("The Guardian", "https://www.theguardian.com/football/rss"),
    ("Sky Sports", "https://www.skysports.com/rss/12040"),
]

# 轉會關鍵字
TRANSFER_KEYWORDS = [
    "transfer", "signs", "signed", "signing", "deal", "bid", 
    "agree", "agreed", "loan", "swap", "contract", "fee", "gossip", "eye", "move", "join"
]

# 五大聯賽傳統豪門辨識字典（減少轉會期洗版）
LEAGUE_TAGS = {
    "英超": [
        "arsenal", "chelsea", "liverpool", "man utd", "manchester united",
        "man city", "manchester city", "tottenham", "spurs"
    ],
    "西甲": [
        "real madrid", "barcelona", "barca", "atletico madrid", "atletico"
    ],
    "意甲": [
        "juventus", "juve", "ac milan", "inter milan", "inter", "roma", "napoli"
    ],
    "德甲": [
        "bayern munich", "bayern", "borussia dortmund", "dortmund", "bayer leverkusen", "leverkusen"
    ],
    "法甲": [
        "psg", "paris saint-germain", "paris st-germain"
    ]
}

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

def has_word(text, keyword):
    # 使用 \b 進行完整單字比對，避免 inter 誤中 interest/international
    pattern = r"\b" + re.escape(keyword) + r"\b"
    return bool(re.search(pattern, text, re.IGNORECASE))

def detect_leagues(text):
    matched = []
    for league, teams in LEAGUE_TAGS.items():
        if any(has_word(text, team) for team in teams):
            matched.append(league)
    return matched

def check_transfers():
    sent = load_sent()
    new_count = 0

    for source_name, url in RSS_FEEDS:
        feed = feedparser.parse(url)
        for entry in feed.entries[:15]:  # 每個來源檢查最新 15 則
            link = entry.link
            title = entry.title
            summary = entry.get("summary", "")
            combined_text = f"{title} {summary}"

            if link in sent:
                continue

            # 1. 先判斷是不是轉會新聞
            is_transfer = any(has_word(title, kw) for kw in TRANSFER_KEYWORDS) or source_name == "Sky Sports"
            if not is_transfer:
                continue

            # 2. 判斷是否屬於五大聯賽豪門（同時檢查標題與摘要）
            leagues = detect_leagues(combined_text)
            if not leagues:
                continue

            league_tag = " / ".join(leagues)
            msg = (
                f"🚨 <b>[{league_tag}] 豪門轉會快訊</b>\n"
                f"來源：{source_name}\n\n"
                f"{title}\n\n"
                f"🔗 <a href='{link}'>閱讀原文</a>"
            )

           if send_telegram(msg):
                print(f"已發送 [{league_tag}]：{title}")
                sent.add(link)
                new_count += 1
