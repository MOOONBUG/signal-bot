# Trading Signal Bot -- Multilingual Telegram Alerts (EN / KO / ZH)

A demo of the alert-delivery layer for a scraper -> filter -> Telegram signal
bot. Each trade alert is posted in the default language (English) with a
language switch bar at the bottom. Tapping EN / 한국어 / 中文 rewrites the SAME
message in place -- no spam, no duplicate messages.

## Scope of this package (read first)

This package is a **working demo of the alert + multilingual layer**, not the
full production system. Here is exactly what is and is not included:

| Component | Status in this package |
|-----------|------------------------|
| Multilingual Telegram alerts (EN/KO/ZH, in-place switch) | Included, tested |
| Signal filter (confidence / volume / time-window dedupe) | Included, tested |
| One-command personal-data reset for clean handover | Included, tested |
| 24/7 VPS deployment via systemd (auto-restart) | Documented in SOP |
| Login to the private platform + scrape every 5 min | NOT included yet |
| Live wiring of scraped data into the filter -> alerts | NOT included yet |

The scraping stage depends on your platform's exact login flow and page
structure, which are covered by the full technical brief provided after the
screening call and NDA. Once I have that brief, the scraper module plugs into
the same `.env`-driven, `signal_filter` -> Telegram pipeline demonstrated here.

## Live demo

The same BTC/USDT signal rendered in English, Korean, and Chinese -- switched
in place by tapping the language bar at the bottom of the message (no new
messages, no spam). Screenshot from a live run on Telegram:

![Multilingual signal EN/KO/ZH](demo/multilingual_signal_EN_KO_ZH.jpg)

## Why this matters for your project

Your bot serves a private trading operation and may have viewers who read
different languages. Instead of sending three copies of every alert, each
alert carries a one-tap language switcher. The active language is marked with
a bullet. This is the exact pattern I have shipped before for global clients.

## Files

- `signal_bot_demo.py`  - the demo bot (send a sample signal, handle switching)
- `i18n_signals.py`     - the multilingual rendering engine (EN/KO/ZH)
- `.env.example`        - config template; copy to `.env` and fill in
- `README.md`           - this file

## How the language switch works

1. A signal is a structured dict (symbol, action, price, confidence, ...).
2. It is rendered into the default language and posted with a language bar.
3. The message id is cached to disk alongside its data.
4. When a viewer taps a language button, the bot looks up the cached data and
   rewrites that same message via editMessageText in the chosen language.

The cache is persisted to `.lang_cache.json`, so language buttons keep working
on old messages even after the bot restarts (a common gap in naive bots).

## Setup

1. Create a bot with @BotFather (/newbot) and copy the token.
2. Copy `.env.example` to `.env` and fill in:
   - TG_TOKEN  - your BotFather token
   - TG_CHAT   - your numeric chat id (send the bot /start first)
   - DEFAULT_LANG - en / ko / zh
3. Run it:
   ```
   python signal_bot_demo.py send    # post one sample signal
   python signal_bot_demo.py poll    # listen for language-switch taps
   python signal_bot_demo.py both    # do both
   ```

## Notes

- This is a self-contained demo of the alert + i18n layer. The live scraper,
  signal filter, and 24/7 VPS deployment are separate modules of the full
  build.
- No trading, no order placement -- alerts only.
- Do not commit `.env` (it holds your token). `.lang_cache.json` is runtime
  state and can be ignored too.
