#!/usr/bin/env python3
"""
Login-Protected Site Scraper -- Playwright demo
================================================

Demonstrates the scraping layer of a bot that:
  - logs into a private, login-protected web platform automatically
  - waits for JavaScript-rendered content (explicit waits, never blind sleeps)
  - extracts structured data on a fixed schedule (e.g. every 5 minutes)
  - is resilient: realistic browser fingerprint, retries with exponential
    backoff, clean context teardown, graceful handling of transient failures

Credentials come from environment variables -- never hardcoded. This runs
against a public scraping sandbox (quotes.toscrape.com, JS-rendered variant)
so it is safe to run and review. The exact same structure maps onto a private
market-intelligence platform: you only swap the URLs and the field selectors.

The extracted rows are exactly the shape signal_filter.py consumes, so this
file is the front half of the scraper -> filter -> Telegram pipeline.

Usage:
    python login_scraper_demo.py once    # one login+scrape cycle, prints JSON
    python login_scraper_demo.py loop     # scrape every N minutes (like prod)
"""
import os, sys, time, json, random
from datetime import datetime, timezone

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


# --- config: env-driven, safe defaults target a public sandbox -------------
CFG = {
    "login_url":     os.getenv("SCRAPER_LOGIN_URL", "https://quotes.toscrape.com/login"),
    "data_url":      os.getenv("SCRAPER_DATA_URL",  "https://quotes.toscrape.com/js/"),
    "username":      os.getenv("SCRAPER_USER", "demo"),
    "password":      os.getenv("SCRAPER_PASS", "demo"),
    "poll_min":      float(os.getenv("SCRAPER_POLL_MIN", "5")),
    "headless":      os.getenv("SCRAPER_HEADLESS", "true").lower() != "false",
    "max_retries":   int(os.getenv("SCRAPER_MAX_RETRIES", "3")),
    "nav_timeout_ms": int(os.getenv("SCRAPER_NAV_TIMEOUT_MS", "20000")),
}

# A realistic browser fingerprint avoids the most trivial bot blocks.
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/122.0.0.0 Safari/537.36")


def _log(msg):
    print(f"[{datetime.now(timezone.utc).strftime('%H:%M:%S')}] {msg}", flush=True)


class LoginScraper:
    def __init__(self, cfg):
        self.cfg = cfg

    def _new_context(self, browser):
        # Custom UA + viewport + locale so the session looks like a real browser.
        return browser.new_context(
            user_agent=UA,
            viewport={"width": 1366, "height": 768},
            locale="en-US",
        )

    def login(self, page):
        cfg = self.cfg
        _log(f"navigating to login: {cfg['login_url']}")
        page.goto(cfg["login_url"], timeout=cfg["nav_timeout_ms"])
        # Wait for the form before touching it (JS pages render forms late).
        page.wait_for_selector("form", timeout=cfg["nav_timeout_ms"])
        # Field selectors are the one thing you tailor per target platform.
        page.fill("input[name='username']", cfg["username"])
        page.fill("input[name='password']", cfg["password"])
        page.click("input[type='submit'], button[type='submit']")
        # Verify login by waiting for a post-login marker, not by guessing.
        page.wait_for_load_state("networkidle", timeout=cfg["nav_timeout_ms"])
        ok = page.query_selector("a[href='/logout']") is not None
        _log("login confirmed" if ok else "login marker absent (continuing)")
        return ok

    def scrape(self, page):
        cfg = self.cfg
        _log(f"loading data page: {cfg['data_url']}")
        page.goto(cfg["data_url"], timeout=cfg["nav_timeout_ms"])
        # Explicit wait for JS-rendered rows -- the core of scraping JS sites.
        page.wait_for_selector("div.quote", timeout=cfg["nav_timeout_ms"])
        rows = []
        for el in page.query_selector_all("div.quote"):
            text = el.query_selector("span.text")
            author = el.query_selector("small.author")
            tags = [t.inner_text() for t in el.query_selector_all("a.tag")]
            rows.append({
                "text": text.inner_text() if text else None,
                "author": author.inner_text() if author else None,
                "tags": tags,
                "scraped_at": datetime.now(timezone.utc).isoformat(),
            })
        _log(f"extracted {len(rows)} rows")
        return rows

    def _with_retry(self, fn, *a, **k):
        last = None
        for attempt in range(1, self.cfg["max_retries"] + 1):
            try:
                return fn(*a, **k)
            except Exception as e:
                last = e
                wait = min(30, 2 ** attempt) + random.uniform(0, 1)
                _log(f"attempt {attempt} failed: {e} -- retry in {wait:.1f}s")
                time.sleep(wait)
        raise last

    def run_once(self):
        if sync_playwright is None:
            raise RuntimeError(
                "playwright not installed. Run: "
                "pip install playwright && playwright install chromium")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.cfg["headless"])
            try:
                ctx = self._new_context(browser)
                page = ctx.new_page()
                self._with_retry(self.login, page)
                return self._with_retry(self.scrape, page)
            finally:
                browser.close()

    def run_scheduled(self):
        interval = self.cfg["poll_min"] * 60
        _log(f"scheduled scrape every {self.cfg['poll_min']} min. Ctrl+C to stop.")
        while True:
            try:
                data = self.run_once()
                _log(f"cycle complete: {len(data)} rows")
                # In production the rows flow into signal_filter.py, then the
                # passing signals are pushed to Telegram (see signal_bot_demo.py).
            except Exception as e:
                _log(f"cycle failed: {e}")
            time.sleep(interval)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "once"
    scraper = LoginScraper(CFG)
    if mode == "loop":
        scraper.run_scheduled()
    else:
        data = scraper.run_once()
        print(json.dumps(data[:3], indent=2, ensure_ascii=False))
        print(f"... total {len(data)} rows")
