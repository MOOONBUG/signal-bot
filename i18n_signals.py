# i18n_signals.py
"""
Multilingual rendering for trading-signal Telegram alerts.

One structured signal dict can be rendered into English / Korean / Chinese.
Each alert is posted with a language bar at the bottom; tapping a language
button rewrites the SAME message in place via editMessageText.

Self-contained: safe to import from the bot and to unit-test on its own.
"""
import os, json, threading
from collections import OrderedDict

SUPPORTED = ("en", "ko", "zh")
DEFAULT_LANG = os.getenv("DEFAULT_LANG", "en")
if DEFAULT_LANG not in SUPPORTED:
    DEFAULT_LANG = "en"

LANG_LABELS = {"en": "EN", "ko": "\ud55c\uad6d\uc5b4", "zh": "\u4e2d\u6587"}

# --- field-label / word translations --------------------------------------
LANG = {
    "title":      {"en": "TRADING SIGNAL", "ko": "\ud2b8\ub808\uc774\ub529 \uc2dc\uadf8\ub110", "zh": "\u4ea4\u6613\u4fe1\u53f7"},
    "symbol":     {"en": "Symbol",     "ko": "\uc885\ubaa9",     "zh": "\u6807\u7684"},
    "action":     {"en": "Action",     "ko": "\uc561\uc158",     "zh": "\u65b9\u5411"},
    "price":      {"en": "Price",      "ko": "\uac00\uaca9",     "zh": "\u4ef7\u683c"},
    "confidence": {"en": "Confidence", "ko": "\uc2e0\ub8b0\ub3c4", "zh": "\u7f6e\u4fe1\u5ea6"},
    "volume":     {"en": "Volume",     "ko": "\uac70\ub798\ub7c9", "zh": "\u6210\u4ea4\u91cf"},
    "timeframe":  {"en": "Timeframe",  "ko": "\uc2dc\uac04\ub300", "zh": "\u5468\u671f"},
    "source":     {"en": "Source",     "ko": "\ucd9c\ucc98",     "zh": "\u6570\u636e\u6e90"},
    "time":       {"en": "Time",       "ko": "\uc2dc\uac04",     "zh": "\u65f6\u95f4"},
    "BUY":        {"en": "BUY",  "ko": "\ub9e4\uc218", "zh": "\u4e70\u5165"},
    "SELL":       {"en": "SELL", "ko": "\ub9e4\ub3c4", "zh": "\u5356\u51fa"},
    "HOLD":       {"en": "HOLD", "ko": "\uad00\ub9dd", "zh": "\u89c2\u671b"},
}

def t(key, lang):
    row = LANG.get(key)
    if not row:
        return key
    return row.get(lang) or row.get("en") or key

def render_signal(data, lang):
    act = str(data.get("action", "")).upper()
    dot = {"BUY": "\U0001F7E2", "SELL": "\U0001F534", "HOLD": "\u26AA"}.get(act, "")
    conf = data.get("confidence", 0) or 0
    vol = data.get("volume", 0) or 0
    lines = [
        f"{dot} *{t('title', lang)}*",
        "",
        f"{t('symbol', lang)}: `{data.get('symbol','')}`",
        f"{t('action', lang)}: *{t(act, lang)}*",
        f"{t('price', lang)}: `${data.get('price','')}`",
        f"{t('confidence', lang)}: `{conf:.0%}`",
        f"{t('volume', lang)}: `{vol:,}`",
        f"{t('timeframe', lang)}: `{data.get('timeframe','')}`",
        f"{t('source', lang)}: `{data.get('source','')}`",
        f"{t('time', lang)}: `{data.get('timestamp','')}`",
    ]
    return "\n".join(lines)

RENDERERS = {"signal": render_signal}

def render(msg_type, data, lang):
    return RENDERERS.get(msg_type, render_signal)(data, lang)

def lang_keyboard(cur_lang):
    row = []
    for code in SUPPORTED:
        label = LANG_LABELS[code]
        if code == cur_lang:
            label = "\u2022 " + label   # bullet marks the active language
        row.append({"text": label, "callback_data": "L|" + code})
    return {"inline_keyboard": [row]}

# --- message cache (message_id -> (msg_type, data)) with disk persistence ---
_CACHE = OrderedDict()
_LOCK = threading.Lock()
_MAX = 500
_CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".lang_cache.json")

def _cache_save():
    try:
        with _LOCK:
            snap = {k: [v[0], v[1]] for k, v in _CACHE.items()}
        tmp = _CACHE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(snap, f, ensure_ascii=False)
        os.replace(tmp, _CACHE_FILE)
    except Exception:
        pass

def _cache_load():
    try:
        with open(_CACHE_FILE, encoding="utf-8") as f:
            snap = json.load(f)
        with _LOCK:
            for k, v in snap.items():
                _CACHE[k] = (v[0], v[1])
    except Exception:
        pass

def cache_put(mid, msg_type, data):
    if mid is None:
        return
    with _LOCK:
        _CACHE[str(mid)] = (msg_type, data)
        _CACHE.move_to_end(str(mid))
        while len(_CACHE) > _MAX:
            _CACHE.popitem(last=False)
    _cache_save()

def cache_get(mid):
    with _LOCK:
        return _CACHE.get(str(mid))

_cache_load()
