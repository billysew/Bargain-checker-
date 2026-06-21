"""Daily markdown report generator."""

from __future__ import annotations

import logging
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Optional

from config.settings import REPORTS_DIR
from database.db import Database
from pricing.scorer import build_score_reason

logger = logging.getLogger(__name__)


def _format_price(p: Optional[float]) -> str:
    if p is None:
        return "N/A"
    return f"£{p:.2f}"


def _format_pct(p: Optional[float]) -> str:
    if p is None:
        return "N/A"
    return f"{p:.0f}%"


def _score_bar(score: float) -> str:
    """Visual score bar: ████░░░░░░  (10 chars)."""
    filled = round(score)
    return "█" * filled + "░" * (10 - filled)


def _product_block(rank: int, product: dict[str, Any], score: dict[str, Any]) -> str:
    """Render a single ranked product as a markdown block."""
    buy_flag = " 🚨 **BUY IMMEDIATELY**" if score.get("buy_immediately") else ""
    reason   = build_score_reason(product, score)

    return f"""
### {rank}. {product.get("brand", "Unknown")} – {product.get("name", "?")}
{buy_flag}

| Field               | Value |
|---------------------|-------|
| **TK Maxx Price**   | {_format_price(product.get("current_price"))} |
| **Verified Price**  | {_format_price(score.get("verified_market_price"))} |
| **Saving**          | {_format_pct(score.get("saving_pct"))} |
| **Score**           | {score.get("total_score", 0):.1f}/10  {_score_bar(score.get("total_score", 0))} |
| **Category**        | {product.get("category", "").replace("_", " ").title()} |
| **Colour**          | {product.get("colour", "N/A")} |
| **URL**             | [{product.get("url", "N/A")}]({product.get("url", "#")}) |

> {reason}

---
""".lstrip()


def generate_report(db: Database, report_date: Optional[date] = None) -> Path:
    """
    Build a full daily bargain report and save it to the reports/output directory.
    Returns the path to the generated file.
    """
    today     = report_date or date.today()
    date_str  = today.isoformat()
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # ── Fetch data from DB ────────────────────────────────────────────────────
    tkmaxx_top   = db.get_top_scores(source="tkmaxx",   limit=10)
    home_top     = db.get_top_scores(source="homesense", limit=10)
    buy_now      = db.get_buy_immediately()
    price_drops  = db.get_price_drops(hours=24)
    new_arrivals = db.get_new_arrivals(hours=24)
    stats        = db.stats()

    # Cross-category top 5
    all_scored  = db.get_top_scores(limit=20)
    weekly_top5 = all_scored[:5]

    # ── Build markdown ────────────────────────────────────────────────────────
    lines: list[str] = []

    lines.append(f"# Bargain Hunter Daily Report — {date_str}\n")
    lines.append(f"*Generated: {timestamp}*\n")
    lines.append("")

    # Stats summary
    lines.append("## Today's Summary\n")
    lines.append(f"| Metric | Value |")
    lines.append(f"|--------|-------|")
    lines.append(f"| Products tracked | {stats.get('total_products', 0)} |")
    lines.append(f"| TK Maxx | {stats.get('tkmaxx', 0)} |")
    lines.append(f"| Homesense | {stats.get('homesense', 0)} |")
    lines.append(f"| Buy Immediately deals | {stats.get('buy_immediately', 0)} |")
    lines.append(f"| Average score | {stats.get('avg_score', 0)} |")
    lines.append("")

    # Buy immediately section
    if buy_now:
        lines.append("---\n")
        lines.append("## 🚨 BUY IMMEDIATELY – Do Not Miss These\n")
        lines.append(
            "> These items score 60%+ savings, 8+ brand score, and 8+ style score. "
            "Stock moves fast.\n"
        )
        for i, item in enumerate(buy_now[:5], 1):
            lines.append(_product_block(i, item, item))

    # TK Maxx top 10
    lines.append("---\n")
    lines.append("## Top 10 TK Maxx Bargains\n")
    if tkmaxx_top:
        for i, item in enumerate(tkmaxx_top, 1):
            lines.append(_product_block(i, item, item))
    else:
        lines.append("*No scored products yet – run the scraper and verifier first.*\n")

    # Homesense top 10
    lines.append("---\n")
    lines.append("## Top 10 Homesense Bargains\n")
    if home_top:
        for i, item in enumerate(home_top, 1):
            lines.append(_product_block(i, item, item))
    else:
        lines.append("*No scored products yet.*\n")

    # Weekly top 5
    lines.append("---\n")
    lines.append("## Top 5 Best Buys This Week (Cross-Category)\n")
    if weekly_top5:
        for i, item in enumerate(weekly_top5, 1):
            lines.append(_product_block(i, item, item))
    else:
        lines.append("*Not enough data yet.*\n")

    # Overall winner
    lines.append("---\n")
    lines.append("## Overall Winner\n")
    winner = all_scored[0] if all_scored else None
    if winner:
        reason = build_score_reason(winner, winner)
        lines.append(
            f"**{winner.get('brand')} – {winner.get('name')}** "
            f"(Score: {winner.get('total_score', 0):.1f}/10)\n"
        )
        lines.append(f"{reason}\n")
        lines.append(
            f"At £{winner.get('current_price', 0):.2f} versus a verified market "
            f"price of {_format_price(winner.get('verified_market_price'))}, "
            f"this represents a saving of {_format_pct(winner.get('saving_pct'))} "
            f"on a genuinely premium product with timeless appeal."
        )
    else:
        lines.append("*Run a full scrape + verify cycle to identify the winner.*\n")

    # Price drops
    if price_drops:
        lines.append("\n---\n")
        lines.append("## Recent Price Drops (Last 24h)\n")
        lines.append("| Brand | Product | Was | Now | Drop |")
        lines.append("|-------|---------|-----|-----|------|")
        for pd in price_drops[:10]:
            lines.append(
                f"| {pd.get('brand','')} | {pd.get('name','')} | "
                f"£{pd.get('old_price',0):.2f} | £{pd.get('new_price',0):.2f} | "
                f"{pd.get('drop_pct',0):.1f}% |"
            )

    # New arrivals
    if new_arrivals:
        lines.append("\n---\n")
        lines.append("## New Arrivals (Last 24h)\n")
        lines.append("| Brand | Product | Price | Score |")
        lines.append("|-------|---------|-------|-------|")
        for na in new_arrivals[:10]:
            lines.append(
                f"| {na.get('brand','')} | {na.get('name','')} | "
                f"£{na.get('current_price',0):.2f} | "
                f"{na.get('total_score') or 'N/A'} |"
            )

    lines.append("\n---\n")
    lines.append("*Report generated by Bargain Hunter — prices verified against live UK retailers.*\n")

    # ── Write file ────────────────────────────────────────────────────────────
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    output_path = REPORTS_DIR / f"bargains_{date_str}.md"
    output_path.write_text("\n".join(lines), encoding="utf-8")

    db.record_report(date_str, str(output_path))
    logger.info("Report written: %s", output_path)
    return output_path
