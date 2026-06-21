"""Base Playwright scraper – handles browser lifecycle, scroll, retries."""

from __future__ import annotations

import logging
import random
import time
from abc import ABC, abstractmethod
from typing import Any, Optional

from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    sync_playwright,
)

from config.settings import SCRAPER

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """
    Abstract base for all site scrapers.

    Subclasses must implement:
        - ``source`` property (str identifier)
        - ``scrape_category(page, category_name, url)``
    """

    source: str = ""

    def __init__(self) -> None:
        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None

    # ── Browser lifecycle ─────────────────────────────────────────────────────

    def start(self) -> None:
        """Launch Playwright browser."""
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(
            headless=SCRAPER["headless"],
            slow_mo=SCRAPER["slow_mo"],
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
            ],
        )
        self._context = self._browser.new_context(
            user_agent=random.choice(SCRAPER["user_agents"]),
            viewport={"width": 1440, "height": 900},
            locale="en-GB",
            timezone_id="Europe/London",
            extra_http_headers={
                "Accept-Language": "en-GB,en;q=0.9",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            },
        )
        # Hide Playwright detection signals
        self._context.add_init_script(
            "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"
        )
        logger.info("Browser started (%s)", self.source)

    def stop(self) -> None:
        """Tear down browser cleanly."""
        if self._context:
            self._context.close()
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()
        logger.info("Browser stopped (%s)", self.source)

    def __enter__(self) -> "BaseScraper":
        self.start()
        return self

    def __exit__(self, *_: Any) -> None:
        self.stop()

    # ── Page helpers ──────────────────────────────────────────────────────────

    def _new_page(self) -> Page:
        assert self._context, "Call start() first"
        page = self._context.new_page()
        page.set_default_timeout(SCRAPER["page_timeout"])
        return page

    def _navigate(self, page: Page, url: str) -> bool:
        """Navigate with retry logic; returns True on success."""
        for attempt in range(1, SCRAPER["retry_attempts"] + 1):
            try:
                page.goto(url, wait_until="domcontentloaded")
                self._human_pause()
                return True
            except Exception as exc:
                logger.warning("Navigate attempt %d/%d failed: %s", attempt, SCRAPER["retry_attempts"], exc)
                if attempt < SCRAPER["retry_attempts"]:
                    time.sleep(SCRAPER["retry_delay"] * attempt)
        logger.error("All navigation attempts failed for %s", url)
        return False

    def _human_pause(self, extra: float = 0.0) -> None:
        """Random pause to mimic human behaviour."""
        delay = random.uniform(SCRAPER["rate_limit_min"], SCRAPER["rate_limit_max"]) + extra
        time.sleep(delay)

    def _scroll_to_bottom(self, page: Page) -> int:
        """
        Scroll page until no new products appear or max attempts reached.
        Returns total number of product elements found.
        """
        max_attempts  = SCRAPER["max_scroll_attempts"]
        pause         = SCRAPER["scroll_pause"]
        last_count    = 0
        empty_scrolls = 0

        for attempt in range(max_attempts):
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(pause)

            # Try to click any "Load More" / "Show More" button
            self._click_load_more(page)

            current_count = self._count_products(page)
            logger.debug("Scroll %d: %d products", attempt + 1, current_count)

            if current_count == last_count:
                empty_scrolls += 1
                if empty_scrolls >= 3:
                    logger.info("No new products after %d empty scrolls – stopping", empty_scrolls)
                    break
            else:
                empty_scrolls = 0
                last_count = current_count

            if current_count >= SCRAPER["max_products_per_category"]:
                logger.info("Reached max products cap (%d)", SCRAPER["max_products_per_category"])
                break

        return last_count

    def _click_load_more(self, page: Page) -> None:
        """Try to click any visible "load more" button."""
        selectors = [
            "button:has-text('Load More')",
            "button:has-text('Show More')",
            "a:has-text('Load More')",
            "[data-testid='load-more']",
            ".load-more",
        ]
        for sel in selectors:
            try:
                btn = page.query_selector(sel)
                if btn and btn.is_visible():
                    btn.click()
                    time.sleep(1.5)
                    return
            except Exception:
                pass

    def _count_products(self, page: Page) -> int:
        """Count current product cards on the page – override in subclass if needed."""
        return len(page.query_selector_all(self._product_card_selector()))

    @abstractmethod
    def _product_card_selector(self) -> str:
        """CSS selector that matches individual product cards."""

    @abstractmethod
    def scrape_category(self, page: Page, category_name: str, url: str) -> list[dict[str, Any]]:
        """Scrape all products from one category page."""

    # ── Public interface ──────────────────────────────────────────────────────

    def scrape_all(self, categories: dict[str, str]) -> list[dict[str, Any]]:
        """
        Iterate over category URL map and return combined product list.
        ``categories`` is {name: relative_url_or_full_url}.
        """
        all_products: list[dict[str, Any]] = []
        page = self._new_page()

        for cat_name, url in categories.items():
            logger.info("[%s] Scraping category: %s", self.source, cat_name)
            try:
                products = self.scrape_category(page, cat_name, url)
                logger.info("[%s] %s → %d products", self.source, cat_name, len(products))
                all_products.extend(products)
            except Exception as exc:
                logger.error("[%s] Failed scraping %s: %s", self.source, cat_name, exc, exc_info=True)

        page.close()
        return all_products
