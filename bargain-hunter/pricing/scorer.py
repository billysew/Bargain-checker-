"""
Bargain scoring engine.

Produces a composite 0–10 score for each product based on:
  - Savings vs verified market price  (40%)
  - Brand desirability                (20%)
  - Style / timelessness              (15%)
  - Review quality                    (15%)
  - Size / stock availability         (10%)
"""

from __future__ import annotations

import json
import logging
from typing import Any, Optional

from config.brands import get_brand_score
from config.settings import SCORING
from config.style_rules import score_style

logger = logging.getLogger(__name__)

_W = SCORING["weights"]
_BUY = SCORING["buy_immediately"]


# ── Sub-scorers ───────────────────────────────────────────────────────────────

def score_savings(tk_price: float, market_price: Optional[float]) -> tuple[float, Optional[float]]:
    """
    Returns (savings_score 0–10, saving_pct | None).

    Saving % → Score mapping:
      ≥ 70%  → 10
      ≥ 60%  → 9
      ≥ 50%  → 8
      ≥ 40%  → 7
      ≥ 30%  → 6
      ≥ 20%  → 4
      ≥ 10%  → 2
      < 10%  → 0
    """
    if market_price is None or market_price <= 0 or tk_price >= market_price:
        return 0.0, None

    pct = (market_price - tk_price) / market_price * 100

    if pct >= 70:
        return 10.0, round(pct, 1)
    if pct >= 60:
        return 9.0, round(pct, 1)
    if pct >= 50:
        return 8.0, round(pct, 1)
    if pct >= 40:
        return 7.0, round(pct, 1)
    if pct >= 30:
        return 6.0, round(pct, 1)
    if pct >= 20:
        return 4.0, round(pct, 1)
    if pct >= 10:
        return 2.0, round(pct, 1)
    return 0.0, round(pct, 1)


def score_availability(sizes_json: str | list) -> float:
    """
    Returns 0–10 based on number of available sizes.
      ≥ 6 sizes → 10
      4–5 sizes → 8
      2–3 sizes → 6
      1 size    → 4
      0 sizes   → 2  (in stock but size info unavailable)
    """
    if isinstance(sizes_json, str):
        try:
            sizes = json.loads(sizes_json)
        except (json.JSONDecodeError, TypeError):
            sizes = []
    else:
        sizes = sizes_json or []

    n = len(sizes)
    if n == 0:
        return 2.0   # in stock, no size detail
    if n == 1:
        return 4.0
    if n <= 3:
        return 6.0
    if n <= 5:
        return 8.0
    return 10.0


def score_reviews(brand: str, product_name: str) -> float:
    """
    Placeholder review scorer.

    In production this would query Trustpilot, Feefo, or an AI model.
    For now it returns a brand-influenced heuristic score.
    Premium brands with known quality reputations get higher scores.
    """
    brand_sc = get_brand_score(brand)
    # Scale brand score (0–10) → review proxy (5–9)
    return round(5.0 + (brand_sc / 10.0) * 4.0, 1)


# ── Composite scorer ──────────────────────────────────────────────────────────

def compute_score(product: dict[str, Any], market_price: Optional[float]) -> dict[str, Any]:
    """
    Given a product dict and its verified market price, return a full score dict.

    Expected product keys:
        brand, name, colour, current_price, sizes_available
    """
    brand    = product.get("brand", "")
    name     = product.get("name", "")
    colour   = product.get("colour", "")
    tk_price = float(product.get("current_price", 0))
    sizes    = product.get("sizes_available", "[]")

    # ── Individual component scores ───────────────────────────────────────────
    sav_score, saving_pct = score_savings(tk_price, market_price)
    brand_score           = get_brand_score(brand)
    style_sc              = score_style(name, colour)
    review_sc             = score_reviews(brand, name)
    avail_sc              = score_availability(sizes)

    # ── Weighted composite ────────────────────────────────────────────────────
    total = (
        sav_score   * _W["savings"]
        + brand_score * _W["brand"]
        + style_sc    * _W["style"]
        + review_sc   * _W["review"]
        + avail_sc    * _W["availability"]
    )
    total = round(min(10.0, max(0.0, total)), 2)

    # ── Buy Immediately flag ──────────────────────────────────────────────────
    buy_immediately = (
        saving_pct is not None
        and saving_pct  >= _BUY["min_savings_pct"]
        and brand_score >= _BUY["min_brand_score"]
        and style_sc    >= _BUY["min_style_score"]
    )

    return {
        "product_id":           product["product_id"],
        "source":               product["source"],
        "total_score":          total,
        "savings_score":        round(sav_score,   2),
        "brand_score":          round(brand_score, 2),
        "style_score":          round(style_sc,    2),
        "review_score":         round(review_sc,   2),
        "availability_score":   round(avail_sc,    2),
        "verified_market_price": market_price,
        "saving_pct":           saving_pct,
        "buy_immediately":      buy_immediately,
    }


def score_batch(
    products: list[dict[str, Any]],
    market_prices: dict[str, Optional[float]],
) -> list[dict[str, Any]]:
    """
    Score a list of products.

    ``market_prices`` maps product_id → verified median price (or None).
    """
    scores: list[dict[str, Any]] = []
    for product in products:
        pid          = product["product_id"]
        market_price = market_prices.get(pid)
        score        = compute_score(product, market_price)
        scores.append(score)

    scores.sort(key=lambda s: s["total_score"], reverse=True)
    return scores


def build_score_reason(product: dict[str, Any], score: dict[str, Any]) -> str:
    """Generate a human-readable explanation of why this product scored as it did."""
    parts: list[str] = []
    brand    = product.get("brand", "Unknown")
    tk_price = product.get("current_price", 0)
    mkt      = score.get("verified_market_price")
    pct      = score.get("saving_pct")

    if pct and pct >= 50:
        parts.append(f"Exceptional {pct:.0f}% saving vs verified market price")
    elif pct and pct >= 30:
        parts.append(f"Strong {pct:.0f}% saving vs market")

    brand_sc = score.get("brand_score", 0)
    if brand_sc >= 9:
        parts.append(f"{brand} is a top-tier premium brand")
    elif brand_sc >= 8:
        parts.append(f"{brand} is a well-regarded premium brand")

    style_sc = score.get("style_score", 0)
    if style_sc >= 8:
        parts.append("Timeless, versatile style")
    elif style_sc < 5:
        parts.append("Trend-driven styling limits long-term value")

    if mkt and tk_price:
        parts.append(f"TK Maxx: £{tk_price:.2f} vs market: £{mkt:.2f}")

    if score.get("buy_immediately"):
        parts.insert(0, "★ BUY IMMEDIATELY ★")

    return " | ".join(parts) if parts else "Decent value for the price"
