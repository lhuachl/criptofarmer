from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from playwright.async_api import async_playwright
from playwright_stealth import stealth_async


class InvestingScraper:
    def __init__(self, config):
        self.config = config
        self.scraper_cfg = config["scraper"]
        self.trading_cfg = config["trading"]
        self.url = self.scraper_cfg["calendar_url"]
        self.allowed_countries = {country.lower() for country in self.scraper_cfg["countries"]}

    def _in_window(self, now_utc: datetime) -> bool:
        start = int(self.trading_cfg["window_start_utc"])
        end = int(self.trading_cfg["window_end_utc"])
        return start <= now_utc.hour < end

    async def get_3star_events(self) -> list[dict]:
        now_utc = datetime.now(timezone.utc)
        if not self._in_window(now_utc):
            return []

        events: list[dict[str, Any]] = []

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()

            if self.scraper_cfg.get("use_stealth", True):
                await stealth_async(page)

            await page.goto(self.url, wait_until="domcontentloaded", timeout=60_000)
            await page.wait_for_timeout(4_000)

            rows = await page.query_selector_all("tr.js-event-item")
            for row in rows:
                country_attr = (await row.get_attribute("data-country")) or ""
                country_text = ((await row.inner_text()) or "").lower()
                country = country_attr.lower() if country_attr else country_text

                if not any(c in country for c in self.allowed_countries):
                    continue

                impact_cell = await row.query_selector("td.sentiment")
                impact_html = (await impact_cell.inner_html()) if impact_cell else ""
                star_count = impact_html.count("grayFullBullishIcon") + impact_html.count("bull")
                if star_count < 3:
                    continue

                time_cell = await row.query_selector("td.time")
                title_cell = await row.query_selector("td.event")
                actual_cell = await row.query_selector("td.act")
                forecast_cell = await row.query_selector("td.fore")
                previous_cell = await row.query_selector("td.prev")

                event = {
                    "scraped_at": now_utc.isoformat(),
                    "timestamp": (await time_cell.inner_text()) if time_cell else "",
                    "country": country_attr or "unknown",
                    "event_name": (await title_cell.inner_text()) if title_cell else "",
                    "actual": (await actual_cell.inner_text()) if actual_cell else None,
                    "forecast": (await forecast_cell.inner_text()) if forecast_cell else None,
                    "previous": (await previous_cell.inner_text()) if previous_cell else None,
                    "impact_stars": 3,
                    "source": self.url,
                }
                events.append(event)

            await browser.close()

        return events
