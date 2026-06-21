"""Unit tests for product extraction utilities."""

from __future__ import annotations

import pytest

from scraper.product_extractor import (
    build_full_url,
    clean_price,
    clean_text,
    make_product_id,
    normalise_brand,
)


class TestCleanPrice:
    def test_standard_gbp(self):
        assert clean_price("£29.99") == 29.99

    def test_no_symbol(self):
        assert clean_price("29.99") == 29.99

    def test_comma_thousands(self):
        assert clean_price("£1,299.00") == 1299.00

    def test_extra_whitespace(self):
        assert clean_price("  £ 49 . 99  ") == 49.99

    def test_none_on_empty(self):
        assert clean_price("") is None

    def test_none_on_garbage(self):
        assert clean_price("FREE") is None

    def test_integer_price(self):
        assert clean_price("£50") == 50.0


class TestCleanText:
    def test_strips_whitespace(self):
        assert clean_text("  hello world  ") == "hello world"

    def test_collapses_internal_spaces(self):
        assert clean_text("hello    world") == "hello world"

    def test_none_returns_empty(self):
        assert clean_text(None) == ""

    def test_empty_string(self):
        assert clean_text("") == ""


class TestMakeProductId:
    def test_extracts_numeric_id_from_url(self):
        url = "https://www.tkmaxx.com/uk/en/polo/p/1234567890"
        pid = make_product_id(url)
        assert pid == "1234567890"

    def test_extracts_alphanumeric_id(self):
        url = "https://www.tkmaxx.com/uk/en/polo/p/ABC123DEF"
        pid = make_product_id(url)
        assert pid == "ABC123DEF"

    def test_fallback_to_uuid_on_no_match(self):
        pid = make_product_id("https://example.com/product")
        # UUID5 format: 8-4-4-4-12
        assert len(pid) == 36

    def test_stable_for_same_url(self):
        url = "https://example.com/no-id-here"
        assert make_product_id(url) == make_product_id(url)


class TestBuildFullUrl:
    def test_relative_path(self):
        result = build_full_url("https://www.tkmaxx.com", "/uk/en/mens/polo")
        assert result == "https://www.tkmaxx.com/uk/en/mens/polo"

    def test_absolute_url_unchanged(self):
        url = "https://www.tkmaxx.com/uk/en/mens/polo"
        assert build_full_url("https://www.tkmaxx.com", url) == url

    def test_strips_trailing_slash_from_base(self):
        result = build_full_url("https://www.tkmaxx.com/", "/uk/en/")
        assert result == "https://www.tkmaxx.com/uk/en/"


class TestNormaliseBrand:
    def test_strips_noise(self):
        assert normalise_brand("  ralph lauren  ") == "Ralph Lauren"

    def test_title_cases(self):
        result = normalise_brand("tommy hilfiger")
        assert result == "Tommy Hilfiger"
