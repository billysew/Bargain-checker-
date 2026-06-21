"""Brand scoring database and lookup utilities."""

from __future__ import annotations

# Brand score (0–10).  10 = most desirable / highest resale premium.
BRAND_SCORES: dict[str, float] = {
    # ── Premium fashion ───────────────────────────────────────────────────────
    "ralph lauren":       9.5,
    "polo ralph lauren":  9.5,
    "barbour":            9.0,
    "paul smith":         9.0,
    "reiss":              8.5,
    "boss":               8.5,
    "hugo boss":          8.5,
    "tommy hilfiger":     8.5,
    "lacoste":            8.5,
    "fred perry":         8.5,
    "gant":               8.0,
    "allsaints":          8.0,
    "calvin klein":       8.0,
    "levi's":             7.5,
    "levis":              7.5,
    "levi strauss":       7.5,
    # ── Footwear / sportswear ─────────────────────────────────────────────────
    "new balance":        9.0,
    "on running":         9.0,
    "on":                 8.5,
    "veja":               8.5,
    "asics":              8.0,
    "adidas originals":   8.5,
    "adidas":             7.5,
    "nike":               8.0,
    "salomon":            8.0,
    "hoka":               8.5,
    "brooks":             7.5,
    "saucony":            7.5,
    # ── Homewares / kitchen ───────────────────────────────────────────────────
    "le creuset":         9.5,
    "ninja":              9.0,
    "weber":              9.0,
    "yeti":               9.0,
    "stanley":            8.5,
    "joseph joseph":      8.5,
    "brabantia":          8.0,
    "oxo":                8.0,
    "philips hue":        8.5,
    "philips":            7.5,
    "keter":              7.5,
    "wüsthof":            9.0,
    "wusthof":            9.0,
    "global":             8.5,
    "zwilling":           8.5,
    "de'longhi":          8.5,
    "delonghi":           8.5,
    "nespresso":          8.0,
    "smeg":               8.5,
    "kitchenaid":         9.0,
    "kenwood":            7.5,
    # ── Mid-tier fashion ──────────────────────────────────────────────────────
    "penguin":            7.0,
    "original penguin":   7.0,
    "hackett":            8.0,
    "ted baker":          7.5,
    "farah":              7.0,
    "pretty green":       7.0,
    "ben sherman":        6.5,
    "superdry":           6.5,
    "timberland":         7.5,
    "columbia":           7.0,
    "the north face":     8.0,
    "patagonia":          8.5,
    "arc'teryx":          9.5,
    "arcteryx":           9.5,
    "stone island":       9.5,
    "cp company":         9.0,
    # ── Generic / unknown ─────────────────────────────────────────────────────
    "unknown":            2.0,
}

# Canonical brand name aliases (lowercase → canonical key in BRAND_SCORES)
BRAND_ALIASES: dict[str, str] = {
    "polo":             "ralph lauren",
    "rl":               "ralph lauren",
    "hilfiger":         "tommy hilfiger",
    "th":               "tommy hilfiger",
    "hugo":             "boss",
    "levi":             "levi's",
    "new bal":          "new balance",
    "nb":               "new balance",
    "adidas orig":      "adidas originals",
    "le creuset":       "le creuset",
    "philips hue":      "philips hue",
    "de longhi":        "de'longhi",
    "wüsthof":          "wüsthof",
    "arc teryx":        "arc'teryx",
    "north face":       "the north face",
}

# Brands that commonly appear as fake / white-label at TK Maxx
LOW_QUALITY_BRANDS: set[str] = {
    "tj collections",
    "designers collection",
    "t.k. collection",
    "no brand",
}


def normalise_brand(raw: str) -> str:
    """Return a lower-cased, alias-resolved brand name."""
    cleaned = raw.strip().lower()
    return BRAND_ALIASES.get(cleaned, cleaned)


def get_brand_score(raw: str) -> float:
    """Return 0–10 brand score, penalising unknown / low-quality brands."""
    if not raw:
        return 2.0
    name = normalise_brand(raw)
    if name in LOW_QUALITY_BRANDS:
        return 1.0
    score = BRAND_SCORES.get(name)
    if score is not None:
        return score
    # Partial match – scan for sub-string hits
    for known, s in BRAND_SCORES.items():
        if known in name or name in known:
            return s * 0.9   # slight discount for fuzzy match
    return 3.0   # unknown brand default
