"""
Free Prothom Alo top-10 digest -> Telegram.
Works with NO AI key. If GEMINI_API_KEY is set, it adds a free AI summary.

Install:  pip install feedparser requests
Env vars: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
Optional: GEMINI_API_KEY (free from aistudio.google.com)
          GEMINI_MODEL   (copy a current model name from AI Studio)
"""
import os
import feedparser
import requests

# Verify this URL in your browser; change it if Prothom Alo's feed moved.
FEED_URL = "https://www.prothomalo.com/feed"


def get_items(limit=10):
    feed = feedparser.parse(FEED_URL)
    return [(e.get("title", ""), e.get("link", "")) for e in feed.entries[:limit]]


def plain_digest(items):
    lines = [f"{i}. {t}\n{l}" for i, (t, l) in enumerate(items, 1)]
    return "Prothom Alo - Top 10\n\n" + "\n\n".join(lines)


def ai_digest(items, key):
    model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
    raw = "\n".join(f"{i}. {t} - {l}" for i, (t, l) in enumerate(items, 1))
    prompt = (
        "Write a numbered digest of these Prothom Alo headlines in Bangla: "
        "one short sentence each, keep the link after it. "
        "Do not add facts that are not in the headlines.\n\n" + raw
    )
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={key}"
    )
    r = requests.post(
        url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=60
    )
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def send_telegram(text):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text[:4000],
              "disable_web_page_preview": True},
        timeout=30,
    ).raise_for_status()


if __name__ == "__main__":
    items = get_items(10)
    if not items:
        raise SystemExit("No items found. Check FEED_URL.")
    text = plain_digest(items)
    key = os.environ.get("GEMINI_API_KEY")
    if key:
        try:
            text = ai_digest(items, key)
        except Exception as e:  # fall back to plain headlines
            print("AI step failed, sending plain headlines:", e)
    send_telegram(text)
    print(text)
