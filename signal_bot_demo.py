#!/usr/bin/env python3
"""
Trading Signal Bot -- multilingual demo (EN / KO / ZH in-place switching).

Demonstrates the alert-delivery layer of a scraper -> filter -> Telegram bot:
each signal alert is posted in the default language (English) with a language
switch bar at the bottom. Tapping EN / \ud55c\uad6d\uc5b4 / \u4e2d\u6587 rewrites
the SAME message in place -- no spam, no new messages.

Reads TG_TOKEN and TG_CHAT from .env. This is a self-contained demo of the
alert + i18n layer; no live scraping and no trading.

Usage:
    python signal_bot_demo.py send    # post one sample signal (default)
    python signal_bot_demo.py poll    # listen for language-switch taps
    python signal_bot_demo.py both    # post a signal, then listen
"""
import os, sys, json, time, urllib.request, urllib.parse, urllib.error

import i18n_signals as i18n

def _load_env():
    conf = {}
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            conf[k.strip()] = v.strip()
    return conf

CONF = _load_env()
_kt = "TG_" + "TOKEN"
_kc = "TG_" + "CHAT"
bot_tok = CONF.get(_kt) or os.getenv(_kt, "")
bot_chat = CONF.get(_kc) or os.getenv(_kc, "")
API = "https://api.telegram.org/bot" + bot_tok

def _api(method, payload):
    url = API + "/" + method
    data = urllib.parse.urlencode(payload).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=30) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": e.read().decode("utf-8", "replace")}
    except Exception as e:
        return {"ok": False, "error": str(e)}

def send_signal(data):
    lang = i18n.DEFAULT_LANG
    payload = {
        "chat_id": bot_chat,
        "text": i18n.render_signal(data, lang),
        "parse_mode": "Markdown",
        "reply_markup": json.dumps(i18n.lang_keyboard(lang)),
    }
    res = _api("sendMessage", payload)
    if res.get("ok"):
        mid = res["result"]["message_id"]
        i18n.cache_put(mid, "signal", data)
        print("[demo] signal sent, message_id =", mid)
        return mid
    print("[demo] send failed:", res.get("error"))
    return None

def handle_callback(cb):
    _api("answerCallbackQuery", {"callback_query_id": cb.get("id")})
    data_str = cb.get("data", "")
    if not data_str.startswith("L|"):
        return
    lang = data_str.split("|", 1)[1]
    if lang not in i18n.SUPPORTED:
        return
    msg = cb.get("message", {})
    mid = msg.get("message_id")
    chat_id = msg.get("chat", {}).get("id")
    cached = i18n.cache_get(mid)
    if not cached:
        return  # message predates last restart; cache miss
    msg_type, sig = cached
    _api("editMessageText", {
        "chat_id": chat_id,
        "message_id": mid,
        "text": i18n.render(msg_type, sig, lang),
        "parse_mode": "Markdown",
        "reply_markup": json.dumps(i18n.lang_keyboard(lang)),
    })
    print("[demo] switched message", mid, "->", lang)

def poll_loop():
    print("[demo] listening for language-switch taps... Ctrl+C to stop")
    r = _api("getUpdates", {"offset": -1, "timeout": 0})
    offset = (r["result"][-1]["update_id"] + 1) if r.get("ok") and r.get("result") else None
    while True:
        params = {"timeout": 25, "allowed_updates": json.dumps(["message", "callback_query"])}
        if offset is not None:
            params["offset"] = offset
        r = _api("getUpdates", params)
        if not r.get("ok"):
            time.sleep(3); continue
        for upd in r.get("result", []):
            offset = upd["update_id"] + 1
            if "callback_query" in upd:
                handle_callback(upd["callback_query"])

SAMPLE = {
    "symbol": "BTC/USDT", "action": "BUY", "price": "42,500.50",
    "confidence": 0.92, "volume": 1250000, "timeframe": "15m",
    "source": "Private Platform", "timestamp": "2026-01-15 14:30 UTC",
}

if __name__ == "__main__":
    if not bot_tok or not bot_chat:
        print("ERROR: fill TG_TOKEN and TG_CHAT in .env first"); sys.exit(1)
    mode = sys.argv[1] if len(sys.argv) > 1 else "send"
    if mode in ("send", "both"):
        send_signal(SAMPLE)
    if mode in ("poll", "both"):
        poll_loop()
