"""
Real retail price verification.

Searches Google Shopping and major UK retailers to determine the genuine
market price of a product, ignoring TK Maxx's own (unreliable) RRP labels.
"""

from __future__ import annotations

import logging
import re
import statistics
import time
from typing import Any, Optional
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

from config.settings import PRICE_VERIFICATION

logger = logging.getLogger(__name__)

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-GB,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

_TIMEOUT = PRICE_VERIFICATION["request_timeout"]


# ── Low-level helpers ─────────────────────────────────────────────────────────

def _get_html(url: str, retries: int = 2) -> Optional[str]:
    for attempt in range(retries + 1):
        try:
            resp = requests.get(url, headers=_HEADERS, timeout=_TIMEOUT)
            if resp.status_code == 200:
                return resp.text
            logger.debug("HTTP %d for %s", resp.status_code, url)
        except requests.RequestException as exc:
            logger.debug("Request error (attempt %d): %s", attempt + 1, exc)
        if attempt < retries:
            time.sleep(2 ** attempt)
    return None


def _extract_prices_from_html(html: str) -> list[float]:
    """Generic price scraper – finds £X.XX patterns in rendered HTML."""
    soup = BeautifulSoup(html, "html.parser")
    raw_text = soup.get_text(" ", strip=True)
    # Match £29.99 or £1,299.00
    matches = re.findall(r"£\s*([\d,]+\.?\d{0,2})", raw_text)
    prices: list[float] = []
    for m in matches:
        try:
            prices.append(float(m.replace(",", "")))
        except ValueError:
            pass
    return prices


# ── Retailer-specific scrapers ────────────────────────────────────────────────

def _search_google_shopping(query: str) -> list[dict[str, Any]]:
    """Scrape Google Shopping results for price signals."""
    url = f"https://www.google.co.uk/search?q={quote_plus(query)}&tbm=shop&hl=en-GB&gl=GB"
    html = _get_html(url)
    if not html:
        return []

    soup   = BeautifulSoup(html, "html.parser")
    results: list[dict[str, Any]] = []

    # Google Shopping result cards
    for item in soup.select(".sh-dgr__content, .KZmu8e, [data-sh-gr]"):
        try:
            price_el  = item.select_one(".T14wmb, .a8Pemb, [class*='price']")
            seller_el = item.select_one(".aULzUe, .E5ocAb, [class*='merchant']")
            title_el  = item.select_one(".Xjkr3b, .tAxDx, [class*='title']")

            price_raw = price_el.get_text(strip=True) if price_el else ""
            price_matches = re.findall(r"£([\d,]+\.?\d{0,2})", price_raw)
            if not price_matches:
                continue

            price    = float(price_matches[0].replace(",", ""))
            seller   = seller_el.get_text(strip=True) if seller_el else ""
            title    = title_el.get_text(strip=True)  if title_el  else ""

            # Skip marketplace sellers and suspicious prices
            skip_sellers = {"marketplace", "ebay", "amazon marketplace", "gumtree", "vinted"}
            if any(s in seller.lower() for s in skip_sellers):
                continue

            results.append({"retailer": seller or "google_shopping", "price": price, "name": title})
        except Exception:
            continue

    return results


def _search_john_lewis(query: str) -> list[dict[str, Any]]:
    url  = f"https://www.johnlewis.com/search?search-term={quote_plus(query)}"
    html = _get_html(url)
    if not html:
        return []

    soup    = BeautifulSoup(html, "html.parser")
    results = []

    for card in soup.select("[data-product-id], .product-card, [class*='ProductCard']"):
        price_el = card.select_one("[class*='price'], .price")
        if not price_el:
            continue
        prices = re.findall(r"£([\d,]+\.?\d{0,2})", price_el.get_text())
        for p in prices:
            try:
                results.append({"retailer": "johnlewis.com", "price": float(p.replace(",", ""))})
            except ValueError:
                pass
    return results


def _search_next(query: str) -> list[dict[str, Any]]:
    url  = f"https://www.next.co.uk/search?w={quote_plus(query)}"
    html = _get_html(url)
    if not html:
        return []
    prices = _extract_prices_from_html(html)
    return [{"retailer": "next.co.uk", "price": p} for p in prices if 1 < p < 2000]


def _search_house_of_fraser(query: str) -> list[dict[str, Any]]:
    url  = f"https://www.houseoffraser.co.uk/search?q={quote_plus(query)}"
    html = _get_html(url)
    if not html:
        return []
    prices = _extract_prices_from_html(html)
    return [{"retailer": "houseoffraser.co.uk", "price": p} for p in prices if 1 < p < 2000]


def _search_end_clothing(query: str) -> list[dict[str, Any]]:
    url  = f"https://www.endclothing.com/gb/catalogsearch/result/?q={quote_plus(query)}"
    html = _get_html(url)
    if not html:
        return []
    prices = _extract_prices_from_html(html)
    return [{"retailer": "endclothing.com", "price": p} for p in prices if 1 < p < 3000]


def _search_amazon(query: str) -> list[dict[str, Any]]:
    url  = f"https://www.amazon.co.uk/s?k={quote_plus(query)}&i=fashion"
    html = _get_html(url)
    if not html:
        return []

    soup    = BeautifulSoup(html, "html.parser")
    results = []

    # Skip "sponsored" and marketplace-only listings
    for item in soup.select("[data-component-type='s-search-result']"):
        sponsored = item.select_one(".s-sponsored-label-info-icon, .s-label-popover")
        if sponsored:
            continue
        price_el = item.select_one(".a-price .a-offscreen, .a-price-whole")
        if not price_el:
            continue
        prices = re.findall(r"[\d,]+\.?\d{0,2}", price_el.get_text())
        for p in prices:
            try:
                results.append({"retailer": "amazon.co.uk", "price": float(p.replace(",", ""))})
            except ValueError:
                pass
    return results


# ── Aggregator ────────────────────────────────────────────────────────────────

RETAILER_FUNCTIONS = [
    _search_google_shopping,
    _search_john_lewis,
    _search_next,
    _search_house_of_fraser,
    _search_end_clothing,
    _search_amazon,
]


def get_market_price(brand: str, name: str) -> dict[str, Any]:
    """
    Search across UK retailers and return:
        {
            "median_price": float | None,
            "sources": [{"retailer": str, "price": float}, ...],
            "min_price": float | None,
            "max_price": float | None,
        }
    """
    query = f"{brand} {name} UK".strip()
    all_results: list[dict[str, Any]] = []

    for fn in RETAILER_FUNCTIONS:
        try:
            results = fn(query)
            all_results.extend(results)
            time.sleep(1.5)  # polite delay between retailer calls
        except Exception as exc:
            logger.warning("Retailer search error (%s): %s", fn.__name__, exc)

    # Filter prices to a plausible range (avoid £0.01 or £99,999 outliers)
    prices = [
        r["price"] for r in all_results
        if isinstance(r.get("price"), (int, float)) and 1.0 < r["price"] < 10_000
    ]

    if not prices:
        return {"median_price": None, "sources": all_results, "min_price": None, "max_price": None}

    # Use median to resist outliers
    median = round(statistics.median(prices), 2) if len(prices) >= 1 else None

    return {
        "median_price": median,
        "sources": all_results,
        "min_price": round(min(prices), 2),
        "max_price": round(max(prices), 2),
    }
