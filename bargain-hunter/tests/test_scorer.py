"""Unit tests for the bargain scoring engine."""

from __future__ import annotations

import pytest

from pricing.scorer import (
    compute_score,
    score_availability,
    score_savings,
)
from config.brands import get_brand_score, normalise_brand
from config.style_rules import score_style


# ── score_savings ─────────────────────────────────────────────────────────────

class TestScoreSavings:
    def test_no_market_price_returns_zero(self):
        sc, pct = score_savings(29.99, None)
        assert sc == 0.0
        assert pct is None

    def test_tk_price_above_market_returns_zero(self):
        sc, pct = score_savings(100.0, 80.0)
        assert sc == 0.0

    def test_70pct_saving_scores_ten(self):
        # market £100, TK £28 → 72% saving → 10
        sc, pct = score_savings(28.0, 100.0)
        assert sc == 10.0
        assert pct is not None and pct >= 70

    def test_60pct_saving_scores_nine(self):
        sc, pct = score_savings(39.0, 100.0)
        assert sc == 9.0

    def test_50pct_saving_scores_eight(self):
        sc, pct = score_savings(49.0, 100.0)
        assert sc == 8.0

    def test_40pct_saving_scores_seven(self):
        sc, pct = score_savings(59.0, 100.0)
        assert sc == 7.0

    def test_30pct_saving_scores_six(self):
        sc, pct = score_savings(69.0, 100.0)
        assert sc == 6.0

    def test_saving_pct_is_correct(self):
        _, pct = score_savings(25.0, 100.0)
        assert pct == 75.0


# ── score_availability ────────────────────────────────────────────────────────

class TestScoreAvailability:
    def test_empty_string_returns_two(self):
        assert score_availability("[]") == 2.0

    def test_empty_list_returns_two(self):
        assert score_availability([]) == 2.0

    def test_one_size_returns_four(self):
        assert score_availability(["M"]) == 4.0

    def test_three_sizes_returns_six(self):
        assert score_availability(["S", "M", "L"]) == 6.0

    def test_five_sizes_returns_eight(self):
        assert score_availability(["XS", "S", "M", "L", "XL"]) == 8.0

    def test_six_plus_sizes_returns_ten(self):
        assert score_availability(["XS", "S", "M", "L", "XL", "XXL"]) == 10.0

    def test_json_string_parsed(self):
        import json
        sizes_json = json.dumps(["S", "M", "L", "XL", "XXL", "XXXL"])
        assert score_availability(sizes_json) == 10.0


# ── get_brand_score ───────────────────────────────────────────────────────────

class TestBrandScore:
    def test_ralph_lauren_scores_high(self):
        assert get_brand_score("Ralph Lauren") >= 9.0

    def test_polo_alias_resolves(self):
        assert get_brand_score("polo") >= 9.0

    def test_unknown_brand_scores_low(self):
        sc = get_brand_score("Zandor Luxury Couture")
        assert sc <= 3.5

    def test_empty_brand_scores_low(self):
        assert get_brand_score("") <= 2.5

    def test_le_creuset_scores_high(self):
        assert get_brand_score("Le Creuset") >= 9.0

    def test_case_insensitive(self):
        assert get_brand_score("BARBOUR") == get_brand_score("barbour")

    def test_normalise_brand(self):
        assert normalise_brand("Polo") == "ralph lauren"
        assert normalise_brand("LEVIS") == "levis"


# ── score_style ───────────────────────────────────────────────────────────────

class TestStyleScore:
    def test_navy_polo_scores_high(self):
        sc = score_style("Classic Polo Shirt", "Navy")
        assert sc >= 7.5

    def test_neon_graphic_tee_scores_low(self):
        sc = score_style("Graphic Tee Neon Slogan", "Neon Yellow")
        assert sc < 5.0

    def test_grey_wool_jumper_scores_high(self):
        sc = score_style("Merino Wool V-Neck Jumper", "Grey")
        assert sc >= 8.0

    def test_plain_white_trainer_scores_high(self):
        sc = score_style("Classic Runner Trainer", "White")
        assert sc >= 7.0

    def test_score_bounded_0_10(self):
        # Should never go outside 0–10 no matter the input
        sc1 = score_style("plain solid white navy grey wool classic minimal", "cream")
        sc2 = score_style("neon camo leopard rhinestone sequin slogan ombre psychedelic", "")
        assert 0 <= sc1 <= 10
        assert 0 <= sc2 <= 10


# ── compute_score ─────────────────────────────────────────────────────────────

class TestComputeScore:
    BASE_PRODUCT = {
        "product_id": "TEST001",
        "source": "tkmaxx",
        "brand": "Ralph Lauren",
        "name": "Classic Polo Shirt",
        "colour": "Navy",
        "current_price": 29.99,
        "sizes_available": ["S", "M", "L", "XL"],
    }

    def test_returns_all_keys(self):
        result = compute_score(self.BASE_PRODUCT, 89.0)
        for key in ("total_score", "savings_score", "brand_score", "style_score",
                    "review_score", "availability_score", "saving_pct", "buy_immediately"):
            assert key in result

    def test_score_bounded_0_10(self):
        result = compute_score(self.BASE_PRODUCT, 89.0)
        assert 0 <= result["total_score"] <= 10

    def test_buy_immediately_flag_fires(self):
        # Ralph Lauren Polo £29.99 vs £89 = 66% saving, brand=9.5, style=high
        result = compute_score(self.BASE_PRODUCT, 89.0)
        assert result["buy_immediately"] is True

    def test_no_market_price_lowers_score(self):
        with_price    = compute_score(self.BASE_PRODUCT, 89.0)
        without_price = compute_score(self.BASE_PRODUCT, None)
        assert without_price["total_score"] < with_price["total_score"]

    def test_unknown_brand_lower_score(self):
        product = {**self.BASE_PRODUCT, "brand": "NoName Co", "product_id": "TEST002"}
        result  = compute_score(product, 89.0)
        rl_result = compute_score(self.BASE_PRODUCT, 89.0)
        assert result["total_score"] < rl_result["total_score"]
