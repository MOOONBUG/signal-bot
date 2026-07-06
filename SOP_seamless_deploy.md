# SOP -- Seamless Deploy & Personal-Data Reset

The whole bot is driven entirely by `.env`. No token, chat id, or personal
data is hardcoded anywhere in the source. That means the SAME folder produces
IDENTICAL behavior on any machine once its own `.env` is filled in -- your
test VPS, or the client's VPS. Nothing about "your" deployment leaks into
theirs.

This SOP covers the full loop:
  1. Test locally / on your own VPS with your own Telegram bot.
  2. Wipe your personal data with one command.
  3. Hand the clean folder to the client (or push to their VPS) -- same result.

--------------------------------------------------------------------
## Why the two deployments are identical

Everything deployment-specific lives in `.env`:

| Key          | What it is                        | Per-deployment |
|--------------|-----------------------------------|----------------|
| TG_TOKEN     | Telegram bot token (@BotFather)   | yes            |
| TG_CHAT      | numeric chat / channel id         | yes            |
| DEFAULT_LANG | en / ko / zh                      | yes (optional) |

The source files (`signal_bot_demo.py`, `i18n_signals.py`, `signal_filter.py`)
never contain any of these. Swap the `.env`, and the exact same code serves a
different bot to a different audience with no edits.

--------------------------------------------------------------------
## Phase 1 -- Test (your bot, your chat)

1. `cp .env.example .env`
2. Edit `.env`: put YOUR BotFather token in TG_TOKEN, YOUR chat id in TG_CHAT.
   (DM your bot `/start` once first, so it may message you.)
3. Run:
   ```
   python signal_bot_demo.py both
   ```
4. On your phone: you get a BTC signal in English. Tap 한국어 / 中文 -- the same
   message rewrites in place. Confirm all three languages look right.

This proves the alert + i18n layer end to end.

--------------------------------------------------------------------
## Phase 2 -- Wipe your personal data (seamless reset)

When your test is done, remove everything that ties the folder to YOU:

```
python reset_personal_data.py            # prompts before deleting
python reset_personal_data.py --force    # no prompt (scripted)
python reset_personal_data.py --fresh    # wipe, then recreate an empty .env
```

Removes: `.env` (your token + chat), `.lang_cache.json` (your cached
messages), `*.log`, `__pycache__/`.
Keeps: all source, `.env.example`, `README.md`, `.gitignore`.

After this the folder is a clean, deliverable package -- no trace of your
token, chat, or test history.

IMPORTANT: deleting `.env` stops the folder from using your token, but the
token itself is still live on Telegram. For a real handoff, also go to
@BotFather -> /revoke to invalidate the test token, or create a brand-new bot
for the client so your test bot and theirs are fully separate.

--------------------------------------------------------------------
## Phase 3 -- Deploy to a VPS (yours or the client's) -- identical steps

Same procedure on either machine; only the `.env` values differ.

1. Copy the clean folder to the VPS (scp / WinSCP / git).
2. On the VPS:
   ```
   cd <folder>
   python3 -m venv .venv && . .venv/bin/activate
   pip install --upgrade pip
   # (demo uses only the standard library; add requirements here if the
   #  full scraper stage brings deps)
   cp .env.example .env
   ```
3. Fill `.env` with THAT deployment's token + chat.
4. Test once in the foreground:
   ```
   python signal_bot_demo.py both
   ```
5. Make it run 24/7 with auto-restart (systemd on Linux VPS):
   ```ini
   # /etc/systemd/system/signal-bot.service
   [Unit]
   Description=Trading Signal Bot
   After=network-online.target

   [Service]
   WorkingDirectory=/root/signal-bot
   ExecStart=/root/signal-bot/.venv/bin/python signal_bot_demo.py poll
   Restart=always
   RestartSec=5

   [Install]
   WantedBy=multi-user.target
   ```
   ```
   systemctl daemon-reload
   systemctl enable --now signal-bot
   systemctl status signal-bot   # active + look for a clean startup line
   ```

Because behavior is 100% from `.env`, your VPS run and the client's VPS run are
byte-for-byte the same code with different credentials -- guaranteed identical
effect.

--------------------------------------------------------------------
## Quick checklist

- [ ] Phase 1: filled MY .env, ran `both`, all 3 languages switch correctly
- [ ] Phase 2: `reset_personal_data.py --force`, confirmed .env/cache/logs gone
- [ ] Phase 2: revoked the test token in @BotFather (or made a fresh bot)
- [ ] Phase 3: copied clean folder, made venv, filled THAT .env
- [ ] Phase 3: foreground test passed, then systemd enabled for 24/7
