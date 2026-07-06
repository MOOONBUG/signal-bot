# signal_filter.py
"""
Multi-layer signal filter for a scraper -> Telegram alert bot.

Raw signals are scraped every few minutes from a login-protected platform.
Before anything is pushed to Telegram, each signal passes three layers:

    Layer 1  confidence gate   -- drop low-confidence noise
    Layer 2  volume gate       -- drop illiquid / thin signals
    Layer 3  duplicate gate     -- suppress the same symbol firing again
                                   inside a configurable time window

The duplicate gate is time-window based (not "seen forever"), so a symbol
can legitimately re-alert once the window has passed -- which is what you
actually want for a 5-minute polling scraper.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple


class SignalValidator:
    """Validate a scraped signal's structure before it is processed."""

    REQUIRED = ("symbol", "action", "price", "volume", "confidence", "timestamp")

    @staticmethod
    def validate(sig: dict) -> Tuple[bool, str]:
        for field in SignalValidator.REQUIRED:
            if field not in sig:
                return False, f"missing field: {field}"
        if not isinstance(sig["price"], (int, float)) or sig["price"] < 0:
            return False, "price must be a positive number"
        if not isinstance(sig["volume"], (int, float)) or sig["volume"] < 0:
            return False, "volume must be a positive number"
        c = sig["confidence"]
        if not isinstance(c, (int, float)) or not (0 <= c <= 1):
            return False, "confidence must be between 0 and 1"
        if str(sig["action"]).upper() not in ("BUY", "SELL", "HOLD"):
            return False, "action must be BUY, SELL, or HOLD"
        return True, ""


class SignalFilter:
    def __init__(self, min_confidence: float = 0.7, min_volume: float = 100_000,
                 duplicate_window_minutes: int = 5):
        self.min_confidence = min_confidence
        self.min_volume = min_volume
        self.window = timedelta(minutes=duplicate_window_minutes)
        # symbol -> last passed timestamp
        self._last_seen: Dict[str, datetime] = {}

    @staticmethod
    def _ts(sig: dict) -> Optional[datetime]:
        t = sig.get("timestamp")
        if isinstance(t, datetime):
            return t
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(str(t), fmt)
            except ValueError:
                continue
        return None

    def _is_duplicate(self, symbol: str, ts: datetime) -> bool:
        """True if the same symbol passed within the dedupe window."""
        last = self._last_seen.get(symbol)
        if last is None:
            return False
        return (ts - last) < self.window

    def apply(self, signals: List[dict]) -> List[dict]:
        passed: List[dict] = []
        for sig in signals:
            ok, err = SignalValidator.validate(sig)
            if not ok:
                print(f"[DROP] invalid signal: {err}")
                continue

            sym = sig["symbol"]
            ts = self._ts(sig) or datetime.utcnow()

            if sig["confidence"] < self.min_confidence:
                print(f"[DROP] {sym}: low confidence {sig['confidence']}")
                continue
            if sig["volume"] < self.min_volume:
                print(f"[DROP] {sym}: low volume {sig['volume']}")
                continue
            if self._is_duplicate(sym, ts):
                print(f"[DROP] {sym}: duplicate within {self.window}")
                continue

            self._last_seen[sym] = ts
            passed.append(sig)
            print(f"[PASS] {sym} {sig['action']} @ ${sig['price']}")
        return passed


def format_for_telegram(sig: dict) -> str:
    """Render a passed signal as a clean Telegram markdown alert."""
    arrow = {"BUY": "\U0001F7E2", "SELL": "\U0001F534", "HOLD": "\u26AA"}.get(
        str(sig["action"]).upper(), "")
    return (
        f"*{sig['symbol']}*  {arrow} `{sig['action']}`\n"
        f"price: `${sig['price']:,}`\n"
        f"volume: `{sig['volume']:,}`\n"
        f"confidence: `{sig['confidence']:.0%}`\n"
        f"time: `{sig['timestamp']}`"
    )


if __name__ == "__main__":
    flt = SignalFilter(min_confidence=0.75, min_volume=50_000,
                       duplicate_window_minutes=5)
    scraped = [
        {"symbol": "BTC/USDT", "action": "BUY",  "price": 42500.50, "volume": 150000, "confidence": 0.92, "timestamp": "2024-01-15 14:30:00"},
        {"symbol": "ETH/USDT", "action": "SELL", "price": 2250.75,  "volume": 30000,  "confidence": 0.88, "timestamp": "2024-01-15 14:31:00"},
        {"symbol": "SOL/USDT", "action": "BUY",  "price": 98.30,    "volume": 120000, "confidence": 0.65, "timestamp": "2024-01-15 14:32:00"},
        {"symbol": "BTC/USDT", "action": "BUY",  "price": 42610.00, "volume": 160000, "confidence": 0.90, "timestamp": "2024-01-15 14:33:00"},  # dup within 5min
        {"symbol": "BTC/USDT", "action": "BUY",  "price": 42990.00, "volume": 170000, "confidence": 0.91, "timestamp": "2024-01-15 14:40:00"},  # window passed -> re-alerts
    ]
    passed = flt.apply(scraped)
    print(f"\nScraped: {len(scraped)}  Passed: {len(passed)}")
    print("\n--- sample Telegram alerts ---")
    for sig in passed:
        print(format_for_telegram(sig))
        print()
