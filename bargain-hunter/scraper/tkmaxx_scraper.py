"""TK Maxx Playwright scraper."""

from __future__ import annotations

import logging
import time
from typing import Any

from playwright.sync_api import Page

from config.settings import TKMAXX
from scraper.base_scraper import BaseScraper
from scraper.product_extractor import (
    build_full_url,
    clean_price,
    clean_text,
    extract_sizes,
    make_product_id,
    normalise_brand,
)

logger = logging.getLogger(__name__)

# ── Selectors ─────────────────────────────────────────────────────────────────
# TK Maxx renders a React SPA; these selectors target the rendered DOM.
_CARD       = "[data-testid='product-tile'], .product-tile, [class*='ProductTile']"
_BRAND      = "[data-testid='product-tile-brand'], .product-brand, [class*='Brand']"
_NAME       = "[data-testid='product-tile-description'], .product-name, [class*='Description']"
_PRICE      = "[data-testid='product-tile-price'], .product-price .price, [class*='Price']"
_RRP        = "[data-testid='product-tile-rrp'], .rrp, [class*='Rrp']"
_COLOUR     = "[data-testid='product-tile-colour'], .product-colour, [class*='Colour']"
_LINK       = "a[href*='/uk/en/']"
_COOKIE_BTN = "button:has-text('Accept'), #onetrust-accept-btn-handler, [id*='accept-cookies']"


class TKMaxxScraper(BaseScraper):
    """Scrapes TK Maxx UK men's clothing categories."""

    source = "tkmaxx"

    def _product_card_selector(self) -> str:
        return _CARD

    # ── Cookie consent ────────────────────────────────────────────────────────

    def _dismiss_cookies(self, page: Page) -> None:
        try:
            page.wait_for_selector(_COOKIE_BTN, timeout=8_000)
            page.click(_COOKIE_BTN)
            time.sleep(1)
            logger.debug("Cookie consent dismissed")
        except Exception:
            pass

    # ── Wait for products ─────────────────────────────────────────────────────

    def _wait_for_products(self, page: Page) -> bool:
        try:
            page.wait_for_selector(_CARD, timeout=20_000)
            return True
        except Exception:
            logger.warning("No product cards found on page")
            return False

    # ── Extract one card ──────────────────────────────────────────────────────

    def _extract_card(self, card: Any, category: str) -> dict[str, Any] | None:
        try:
            brand_el  = card.query_selector(_BRAND)
            name_el   = card.query_selector(_NAME)
            price_el  = card.query_selector(_PRICE)
            rrp_el    = card.query_selector(_RRP)
            colour_el = card.query_selector(_COLOUR)
            link_el   = card.query_selector(_LINK)

            name  = clean_text(name_el.inner_text()  if name_el  else "")
            brand = clean_text(brand_el.inner_text() if brand_el else "")
            if not name and not brand:
                return None

            price_raw = clean_text(price_el.inner_text() if price_el else "")
            price     = clean_price(price_raw)
            if price is None or price <= 0:
                return None

            rrp_raw = clean_text(rrp_el.inner_text() if rrp_el else "")
            rrp     = clean_price(rrp_raw)
            colour  = clean_text(colour_el.inner_text() if colour_el else "")

            href = link_el.get_attribute("href") if link_el else ""
            url  = build_full_url(TKMAXX["base_url"], href) if href else ""

            sizes = extract_sizes(card)
            pid   = make_product_id(url, f"{brand}-{name}")

            return {
                "product_id":      pid,
                "source":          self.source,
                "brand":           normalise_brand(brand),
                "name":            name,
                "category":        category,
                "url":             url,
                "colour":          colour,
                "sizes_available": sizes,
                "current_price":   price,
                "original_rrp":    rrp,
            }
        except Exception as exc:
            logger.debug("Card extraction error: %s", exc)
            return None

    # ── Public scrape method ──────────────────────────────────────────────────

    def scrape_category(self, page: Page, category_name: str, url: str) -> list[dict[str, Any]]:
        full_url = build_full_url(TKMAXX["base_url"], url) if not url.startswith("http") else url

        if not self._navigate(page, full_url):
            return []

        # Handle cookie consent on first page
        self._dismiss_cookies(page)

        if not self._wait_for_products(page):
            return []

        self._scroll_to_bottom(page)

        cards = page.query_selector_all(_CARD)
        logger.info("[tkmaxx] %s: %d cards found", category_name, len(cards))

        products: list[dict[str, Any]] = []
        for card in cards:
            product = self._extract_card(card, category_name)
            if product:
                products.append(product)

        logger.info("[tkmaxx] %s: %d valid products extracted", category_name, len(products))
        return products

    def run(self) -> list[dict[str, Any]]:
        """Convenience method to scrape all configured categories."""
        with self:
            return self.scrape_all(TKMAXX["categories"])
