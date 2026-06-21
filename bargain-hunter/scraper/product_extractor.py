"""Shared helpers for extracting and cleaning product data from DOM elements."""

from __future__ import annotations

import re
import uuid
from typing import Any, Optional

from playwright.sync_api import ElementHandle


def clean_price(raw: str) -> Optional[float]:
    """Parse '£29.99', '£1,299.00', '29,99' → float, or None if unparseable."""
    if not raw:
        return None
    # Strip everything except digits, commas, dots
    stripped = re.sub(r"[^\d.,]", "", raw.strip())
    if not stripped:
        return None

    # Detect European format: 1.299,00 (dot as thousands, comma as decimal)
    if "," in stripped and "." in stripped:
        dot_pos   = stripped.rfind(".")
        comma_pos = stripped.rfind(",")
        if comma_pos > dot_pos:
            # European: 1.299,00 → remove dots, replace last comma with dot
            stripped = stripped.replace(".", "").replace(",", ".")
        else:
            # UK/US: 1,299.00 → remove commas
            stripped = stripped.replace(",", "")
    elif "," in stripped:
        # Could be thousands (1,299) or decimal (29,99)
        parts = stripped.split(",")
        if len(parts) == 2 and len(parts[1]) == 2:
            # Decimal comma: 29,99 → 29.99
            stripped = stripped.replace(",", ".")
        else:
            # Thousands comma: 1,299 → 1299
            stripped = stripped.replace(",", "")

    # Guard against leftover multi-dot situations
    dot_parts = stripped.split(".")
    if len(dot_parts) > 2:
        stripped = dot_parts[0] + "." + dot_parts[1]

    try:
        return float(stripped)
    except ValueError:
        return None


def clean_text(raw: Optional[str]) -> str:
    if not raw:
        return ""
    return " ".join(raw.strip().split())


def extract_sizes(card: ElementHandle) -> list[str]:
    """Extract available sizes from a product card element."""
    size_selectors = [
        ".sizes li",
        "[data-testid='size-option']",
        ".size-selector button",
        ".product-sizes span",
        "[class*='size']",
    ]
    for sel in size_selectors:
        elements = card.query_selector_all(sel)
        if elements:
            sizes = []
            for el in elements:
                text = clean_text(el.inner_text())
                if text and not el.get_attribute("disabled"):
                    sizes.append(text)
            if sizes:
                return sizes
    return []


def make_product_id(url: str, fallback_name: str = "") -> str:
    """Extract product ID from URL or generate a stable hash-based ID."""
    # Try to find a numeric/alphanumeric ID in the URL path
    patterns = [
        r"/p/([A-Z0-9\-]+)",
        r"/(\d{6,})",
        r"productId=([A-Z0-9\-]+)",
        r"/([A-Z0-9]{8,})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url, re.IGNORECASE)
        if match:
            return match.group(1).upper()
    # Fallback: stable UUID from URL string
    return str(uuid.uuid5(uuid.NAMESPACE_URL, url or fallback_name))


def normalise_brand(raw: str) -> str:
    """Strip common noise from scraped brand strings."""
    noise = ["exclusive", "by", "for", "x", "&", "official"]
    cleaned = clean_text(raw)
    for n in noise:
        cleaned = re.sub(rf"\b{n}\b", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip().title()


def build_full_url(base_url: str, path: str) -> str:
    if path.startswith("http"):
        return path
    return base_url.rstrip("/") + "/" + path.lstrip("/")
