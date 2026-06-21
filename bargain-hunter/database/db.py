"""Database access layer – thin wrapper around SQLite."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator, Optional

from config.settings import DB_PATH


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    """Thread-safe SQLite interface for bargain-hunter data."""

    def __init__(self, path: Path = DB_PATH) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    # ── Internal helpers ──────────────────────────────────────────────────────

    @contextmanager
    def _conn(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(self.path, detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        schema_path = Path(__file__).parent / "schema.sql"
        sql = schema_path.read_text()
        with self._conn() as conn:
            conn.executescript(sql)

    # ── Products ──────────────────────────────────────────────────────────────

    def upsert_product(self, product: dict[str, Any]) -> None:
        """Insert or update a product; record price history on change."""
        now = _now()
        sizes_json = json.dumps(product.get("sizes_available", []))
        with self._conn() as conn:
            existing = conn.execute(
                "SELECT current_price FROM products WHERE product_id=? AND source=?",
                (product["product_id"], product["source"]),
            ).fetchone()

            if existing is None:
                conn.execute(
                    """
                    INSERT INTO products
                        (product_id, source, brand, name, category, url,
                         colour, sizes_available, current_price, original_rrp,
                         first_seen, last_seen, in_stock)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,1)
                    """,
                    (
                        product["product_id"],
                        product["source"],
                        product.get("brand", ""),
                        product["name"],
                        product.get("category", ""),
                        product["url"],
                        product.get("colour", ""),
                        sizes_json,
                        product["current_price"],
                        product.get("original_rrp"),
                        now,
                        now,
                    ),
                )
            else:
                conn.execute(
                    """
                    UPDATE products
                    SET brand=?, name=?, category=?, url=?, colour=?,
                        sizes_available=?, current_price=?, original_rrp=?,
                        last_seen=?, in_stock=1
                    WHERE product_id=? AND source=?
                    """,
                    (
                        product.get("brand", ""),
                        product["name"],
                        product.get("category", ""),
                        product["url"],
                        product.get("colour", ""),
                        sizes_json,
                        product["current_price"],
                        product.get("original_rrp"),
                        now,
                        product["product_id"],
                        product["source"],
                    ),
                )

            # Always record price history
            conn.execute(
                "INSERT INTO price_history (product_id, source, price, recorded_at) VALUES (?,?,?,?)",
                (product["product_id"], product["source"], product["current_price"], now),
            )

    def mark_unseen_as_out_of_stock(self, source: str, seen_ids: list[str]) -> None:
        """Products not seen in the latest scrape are marked out of stock."""
        if not seen_ids:
            return
        placeholders = ",".join("?" * len(seen_ids))
        with self._conn() as conn:
            conn.execute(
                f"UPDATE products SET in_stock=0 WHERE source=? AND product_id NOT IN ({placeholders})",
                [source, *seen_ids],
            )

    def get_products(
        self,
        source: Optional[str] = None,
        brand: Optional[str] = None,
        in_stock_only: bool = True,
    ) -> list[dict[str, Any]]:
        query = "SELECT * FROM products WHERE 1=1"
        params: list[Any] = []
        if source:
            query += " AND source=?"
            params.append(source)
        if brand:
            query += " AND LOWER(brand) LIKE ?"
            params.append(f"%{brand.lower()}%")
        if in_stock_only:
            query += " AND in_stock=1"
        with self._conn() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def get_product(self, product_id: str, source: str) -> Optional[dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM products WHERE product_id=? AND source=?",
                (product_id, source),
            ).fetchone()
        return dict(row) if row else None

    def get_price_history(self, product_id: str, source: str) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT price, recorded_at FROM price_history WHERE product_id=? AND source=? ORDER BY recorded_at",
                (product_id, source),
            ).fetchall()
        return [dict(r) for r in rows]

    # ── Market prices ─────────────────────────────────────────────────────────

    def upsert_market_price(
        self,
        product_id: str,
        source: str,
        retailer: str,
        price: float,
        url: str = "",
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO market_prices (product_id, source, retailer, price, url, verified_at)
                VALUES (?,?,?,?,?,?)
                ON CONFLICT(product_id, source, retailer)
                DO UPDATE SET price=excluded.price, url=excluded.url, verified_at=excluded.verified_at
                """,
                (product_id, source, retailer, price, url, _now()),
            )

    def get_market_prices(self, product_id: str, source: str) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT retailer, price, url, verified_at FROM market_prices WHERE product_id=? AND source=?",
                (product_id, source),
            ).fetchall()
        return [dict(r) for r in rows]

    # ── Bargain scores ────────────────────────────────────────────────────────

    def upsert_score(self, score: dict[str, Any]) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO bargain_scores
                    (product_id, source, total_score, savings_score, brand_score,
                     style_score, review_score, availability_score,
                     verified_market_price, saving_pct, buy_immediately, scored_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(product_id, source) DO UPDATE SET
                    total_score=excluded.total_score,
                    savings_score=excluded.savings_score,
                    brand_score=excluded.brand_score,
                    style_score=excluded.style_score,
                    review_score=excluded.review_score,
                    availability_score=excluded.availability_score,
                    verified_market_price=excluded.verified_market_price,
                    saving_pct=excluded.saving_pct,
                    buy_immediately=excluded.buy_immediately,
                    scored_at=excluded.scored_at
                """,
                (
                    score["product_id"],
                    score["source"],
                    score["total_score"],
                    score.get("savings_score", 0),
                    score.get("brand_score", 0),
                    score.get("style_score", 0),
                    score.get("review_score", 0),
                    score.get("availability_score", 0),
                    score.get("verified_market_price"),
                    score.get("saving_pct"),
                    int(score.get("buy_immediately", False)),
                    _now(),
                ),
            )

    def get_top_scores(
        self,
        source: Optional[str] = None,
        limit: int = 20,
        min_score: float = 6.0,
    ) -> list[dict[str, Any]]:
        query = """
            SELECT p.*, bs.total_score, bs.savings_score, bs.brand_score,
                   bs.style_score, bs.review_score, bs.availability_score,
                   bs.verified_market_price, bs.saving_pct, bs.buy_immediately
            FROM bargain_scores bs
            JOIN products p ON p.product_id=bs.product_id AND p.source=bs.source
            WHERE bs.total_score >= ? AND p.in_stock=1
        """
        params: list[Any] = [min_score]
        if source:
            query += " AND p.source=?"
            params.append(source)
        query += " ORDER BY bs.total_score DESC LIMIT ?"
        params.append(limit)
        with self._conn() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def get_buy_immediately(self, source: Optional[str] = None) -> list[dict[str, Any]]:
        query = """
            SELECT p.*, bs.total_score, bs.verified_market_price, bs.saving_pct
            FROM bargain_scores bs
            JOIN products p ON p.product_id=bs.product_id AND p.source=bs.source
            WHERE bs.buy_immediately=1 AND p.in_stock=1
        """
        params: list[Any] = []
        if source:
            query += " AND p.source=?"
            params.append(source)
        query += " ORDER BY bs.total_score DESC"
        with self._conn() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    # ── Reports ───────────────────────────────────────────────────────────────

    def record_report(self, report_date: str, file_path: str) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO daily_reports (report_date, file_path, created_at)
                VALUES (?,?,?)
                ON CONFLICT(report_date) DO UPDATE SET file_path=excluded.file_path, created_at=excluded.created_at
                """,
                (report_date, file_path, _now()),
            )

    # ── Analytics helpers ─────────────────────────────────────────────────────

    def get_price_drops(self, hours: int = 24) -> list[dict[str, Any]]:
        """Products whose price fell within the last N hours."""
        query = """
            SELECT p.brand, p.name, p.source, p.url,
                   ph1.price AS old_price, ph2.price AS new_price,
                   ROUND((ph1.price - ph2.price) / ph1.price * 100, 1) AS drop_pct
            FROM price_history ph1
            JOIN price_history ph2 ON ph1.product_id=ph2.product_id AND ph1.source=ph2.source
            JOIN products p ON p.product_id=ph1.product_id AND p.source=ph1.source
            WHERE ph2.recorded_at > datetime('now', ?)
              AND ph2.price < ph1.price
              AND ph1.recorded_at < ph2.recorded_at
            GROUP BY ph1.product_id, ph1.source
            ORDER BY drop_pct DESC
        """
        with self._conn() as conn:
            rows = conn.execute(query, (f"-{hours} hours",)).fetchall()
        return [dict(r) for r in rows]

    def get_new_arrivals(self, hours: int = 24) -> list[dict[str, Any]]:
        query = """
            SELECT p.*, bs.total_score
            FROM products p
            LEFT JOIN bargain_scores bs ON p.product_id=bs.product_id AND p.source=bs.source
            WHERE p.first_seen > datetime('now', ?)
            ORDER BY bs.total_score DESC
        """
        with self._conn() as conn:
            rows = conn.execute(query, (f"-{hours} hours",)).fetchall()
        return [dict(r) for r in rows]

    def stats(self) -> dict[str, Any]:
        with self._conn() as conn:
            total    = conn.execute("SELECT COUNT(*) FROM products WHERE in_stock=1").fetchone()[0]
            tkmaxx   = conn.execute("SELECT COUNT(*) FROM products WHERE source='tkmaxx' AND in_stock=1").fetchone()[0]
            home     = conn.execute("SELECT COUNT(*) FROM products WHERE source='homesense' AND in_stock=1").fetchone()[0]
            buy_imm  = conn.execute("SELECT COUNT(*) FROM bargain_scores WHERE buy_immediately=1").fetchone()[0]
            avg_sc   = conn.execute("SELECT ROUND(AVG(total_score),2) FROM bargain_scores").fetchone()[0]
        return {
            "total_products": total,
            "tkmaxx": tkmaxx,
            "homesense": home,
            "buy_immediately": buy_imm,
            "avg_score": avg_sc,
        }
