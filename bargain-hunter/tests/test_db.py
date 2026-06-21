"""Unit tests for the database layer."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from database.db import Database


@pytest.fixture
def db(tmp_path: Path) -> Database:
    """Return a fresh Database backed by a temp SQLite file."""
    return Database(path=tmp_path / "test.db")


SAMPLE_PRODUCT = {
    "product_id":      "TEST001",
    "source":          "tkmaxx",
    "brand":           "Ralph Lauren",
    "name":            "Classic Polo Shirt",
    "category":        "mens_polo_shirts",
    "url":             "https://www.tkmaxx.com/uk/en/mens/polo/p/TEST001",
    "colour":          "Navy",
    "sizes_available": ["S", "M", "L", "XL"],
    "current_price":   29.99,
    "original_rrp":    89.99,
}


class TestUpsertProduct:
    def test_insert_new_product(self, db: Database):
        db.upsert_product(SAMPLE_PRODUCT)
        rows = db.get_products(source="tkmaxx")
        assert len(rows) == 1
        assert rows[0]["brand"] == "Ralph Lauren"

    def test_upsert_updates_price(self, db: Database):
        db.upsert_product(SAMPLE_PRODUCT)
        updated = {**SAMPLE_PRODUCT, "current_price": 24.99}
        db.upsert_product(updated)
        rows = db.get_products(source="tkmaxx")
        assert rows[0]["current_price"] == 24.99

    def test_price_history_recorded(self, db: Database):
        db.upsert_product(SAMPLE_PRODUCT)
        db.upsert_product({**SAMPLE_PRODUCT, "current_price": 19.99})
        history = db.get_price_history("TEST001", "tkmaxx")
        assert len(history) == 2
        prices = {h["price"] for h in history}
        assert 29.99 in prices
        assert 19.99 in prices

    def test_sizes_stored_as_json(self, db: Database):
        db.upsert_product(SAMPLE_PRODUCT)
        rows = db.get_products(source="tkmaxx")
        sizes = json.loads(rows[0]["sizes_available"])
        assert "M" in sizes

    def test_mark_unseen_sets_out_of_stock(self, db: Database):
        p2 = {**SAMPLE_PRODUCT, "product_id": "TEST002", "name": "Chinos"}
        db.upsert_product(SAMPLE_PRODUCT)
        db.upsert_product(p2)
        # Only TEST001 seen in latest scrape
        db.mark_unseen_as_out_of_stock("tkmaxx", ["TEST001"])
        rows = db.get_products(source="tkmaxx", in_stock_only=True)
        assert len(rows) == 1
        assert rows[0]["product_id"] == "TEST001"


class TestMarketPrices:
    def test_upsert_and_retrieve(self, db: Database):
        db.upsert_product(SAMPLE_PRODUCT)
        db.upsert_market_price("TEST001", "tkmaxx", "johnlewis.com", 85.0)
        rows = db.get_market_prices("TEST001", "tkmaxx")
        assert len(rows) == 1
        assert rows[0]["price"] == 85.0

    def test_upsert_updates_existing(self, db: Database):
        db.upsert_product(SAMPLE_PRODUCT)
        db.upsert_market_price("TEST001", "tkmaxx", "johnlewis.com", 85.0)
        db.upsert_market_price("TEST001", "tkmaxx", "johnlewis.com", 79.0)
        rows = db.get_market_prices("TEST001", "tkmaxx")
        assert rows[0]["price"] == 79.0


class TestBargainScores:
    def _insert_score(self, db: Database, **overrides):
        base = {
            "product_id":           "TEST001",
            "source":               "tkmaxx",
            "total_score":          8.5,
            "savings_score":        9.0,
            "brand_score":          9.5,
            "style_score":          8.0,
            "review_score":         8.0,
            "availability_score":   8.0,
            "verified_market_price": 89.0,
            "saving_pct":           66.3,
            "buy_immediately":      True,
        }
        db.upsert_product(SAMPLE_PRODUCT)
        db.upsert_score({**base, **overrides})

    def test_upsert_score(self, db: Database):
        self._insert_score(db)
        top = db.get_top_scores(source="tkmaxx", min_score=6.0)
        assert len(top) == 1
        assert top[0]["total_score"] == 8.5

    def test_buy_immediately_filter(self, db: Database):
        self._insert_score(db, buy_immediately=True)
        buys = db.get_buy_immediately()
        assert len(buys) == 1

    def test_min_score_filter(self, db: Database):
        self._insert_score(db, total_score=5.0)
        top = db.get_top_scores(min_score=6.0)
        assert len(top) == 0


class TestStats:
    def test_stats_returns_expected_keys(self, db: Database):
        s = db.stats()
        for key in ("total_products", "tkmaxx", "homesense", "buy_immediately", "avg_score"):
            assert key in s

    def test_stats_counts_correctly(self, db: Database):
        db.upsert_product(SAMPLE_PRODUCT)
        p2 = {**SAMPLE_PRODUCT, "product_id": "H001", "source": "homesense"}
        db.upsert_product(p2)
        s = db.stats()
        assert s["total_products"] == 2
        assert s["tkmaxx"] == 1
        assert s["homesense"] == 1
