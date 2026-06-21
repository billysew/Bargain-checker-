"""Style scoring rules – timeless vs trend-driven items."""

from __future__ import annotations
import re

# Keywords that earn a HIGH style score (timeless / versatile)
HIGH_STYLE_KEYWORDS: list[str] = [
    "navy", "white", "black", "grey", "gray", "charcoal",
    "camel", "stone", "tan", "cream", "burgundy", "forest green",
    "polo", "oxford", "chino", "classic", "slim fit", "regular fit",
    "leather", "suede", "wool", "cashmere", "merino", "cotton",
    "trainer", "sneaker", "runner", "loafer",
    "quilted", "waxed", "parka", "harrington",
    "v-neck", "crew neck", "cable knit",
    "straight leg", "tapered", "slim", "regular",
    "plain", "solid", "minimal",
]

# Keywords that earn a LOW style score (trend / gimmick)
LOW_STYLE_KEYWORDS: list[str] = [
    "neon", "floral print", "animal print", "tie dye", "acid wash",
    "graphic tee", "slogan", "distressed", "ripped", "shredded",
    "camo", "camouflage", "leopard", "zebra",
    "christmas", "halloween", "festive", "novelty",
    "patchwork", "sequin", "rhinestone", "embellished",
    "ombre", "colour block clash", "psychedelic",
    "oversized logo", "allover print",
]


def score_style(product_name: str, colour: str = "") -> float:
    """
    Return a 0–10 style score based on product name and colour keywords.
    Timeless / versatile pieces score high; trend items score low.
    """
    text = f"{product_name} {colour}".lower()

    high_hits = sum(1 for kw in HIGH_STYLE_KEYWORDS if kw in text)
    low_hits  = sum(1 for kw in LOW_STYLE_KEYWORDS  if kw in text)

    base = 6.5  # neutral start
    score = base + (high_hits * 0.5) - (low_hits * 1.5)
    return max(1.0, min(10.0, score))
