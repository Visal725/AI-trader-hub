"""
Avoids opening new trades right around high-impact news releases, when
spreads widen and price can gap/whipsaw violently.

Two modes:
1. Static blackout windows (config.STATIC_NEWS_WINDOWS_UTC) — always works,
   no external dependency.
2. Optional calendar feed — if you wire up a paid/free economic calendar API,
   implement `fetch_calendar_events()` and this class will use it automatically.
"""
import logging
from datetime import datetime, timedelta, timezone

import config

logger = logging.getLogger("mt5_ai_trader.news")


class NewsFilter:
    def __init__(self):
        self.enabled = config.NEWS_FILTER_ENABLED
        self._cached_events: list[datetime] | None = None

    def fetch_calendar_events(self) -> list[datetime]:
        """
        Stub for a real economic-calendar integration (e.g. ForexFactory JSON
        feed, TradingEconomics API, FMP). Return a list of UTC datetimes for
        high-impact events. Left empty by default -> falls back to static
        windows below. Implement this if you have an API key available.
        """
        return []

    def _static_blackouts_today(self) -> list[datetime]:
        now = datetime.now(timezone.utc)
        events = []
        for hhmm in config.STATIC_NEWS_WINDOWS_UTC:
            hh, mm = map(int, hhmm.split(":"))
            events.append(now.replace(hour=hh, minute=mm, second=0, microsecond=0))
        return events

    def is_news_blackout(self, now: datetime | None = None) -> bool:
        if not self.enabled:
            return False
        now = now or datetime.now(timezone.utc)

        events = self.fetch_calendar_events()
        if not events:
            events = self._static_blackouts_today()

        before = timedelta(minutes=config.NEWS_BLACKOUT_MINUTES_BEFORE)
        after = timedelta(minutes=config.NEWS_BLACKOUT_MINUTES_AFTER)

        for event_time in events:
            if event_time - before <= now <= event_time + after:
                logger.info("In news blackout window around %s UTC.", event_time.strftime("%H:%M"))
                return True
        return False
