# Login-Protected Site Scraper (Playwright)

The scraping stage of a scrape -> filter -> Telegram alert pipeline. It logs
into a private, login-protected web platform, waits for JavaScript-rendered
content, and extracts structured data on a fixed schedule.

## What it does

- Logs into a login-protected site automatically (credentials from env vars).
- Waits for JS-rendered content with explicit waits -- never blind sleeps.
- Extracts structured rows on a schedule (default every 5 minutes).
- Resilient by design: realistic browser fingerprint (custom UA / viewport /
  locale) to pass basic bot checks, retries with exponential backoff, clean
  browser-context teardown, graceful handling of transient failures.
- Credentials are environment-driven, never hardcoded.

## Proven on a real VPS

`login_scraper_sample_output.txt` is the actual output of a live run on a
Linux VPS (Ubuntu, Python 3.10, Playwright + headless Chromium): login
confirmed, 10 JS-rendered rows extracted. The demo targets a public scraping
sandbox (quotes.toscrape.com) so it is safe to run and review.

## How it maps to your platform

Only two things change per target site:
1. The URLs (`SCRAPER_LOGIN_URL`, `SCRAPER_DATA_URL`).
2. The field selectors inside `login()` and `scrape()`.

The extracted row shape drops straight into `signal_filter.py`, which then
feeds `signal_bot_demo.py` for the Telegram alert. Same pipeline, end to end.

## Setup

```
pip install playwright && playwright install chromium
# On Linux also: playwright install-deps chromium
```

Config via env vars (all optional; safe sandbox defaults):
`SCRAPER_LOGIN_URL`, `SCRAPER_DATA_URL`, `SCRAPER_USER`, `SCRAPER_PASS`,
`SCRAPER_POLL_MIN`, `SCRAPER_HEADLESS`, `SCRAPER_MAX_RETRIES`.

## Run

```
python login_scraper_demo.py once    # one login+scrape cycle, prints JSON
python login_scraper_demo.py loop    # scrape every N minutes (production mode)
```
