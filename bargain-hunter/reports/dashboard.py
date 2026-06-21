"""Rich terminal dashboard – live view of best deals."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from database.db import Database
from config.settings import SCORING

console = Console()
MIN_SCORE = SCORING["min_display_score"]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _score_colour(score: float) -> str:
    if score >= 9:
        return "bold green"
    if score >= 7:
        return "green"
    if score >= 6:
        return "yellow"
    return "red"


def _price_str(p: Optional[float]) -> str:
    return f"£{p:.2f}" if p is not None else "N/A"


def _saving_str(pct: Optional[float]) -> str:
    if pct is None:
        return "N/A"
    return f"{pct:.0f}%"


# ── Tables ────────────────────────────────────────────────────────────────────

def _build_deals_table(items: list[dict[str, Any]], title: str) -> Table:
    t = Table(title=title, show_header=True, header_style="bold magenta", expand=True)
    t.add_column("#",       style="dim",         width=3,  no_wrap=True)
    t.add_column("Brand",   style="bold white",  width=16, no_wrap=True)
    t.add_column("Product", style="white",       width=28)
    t.add_column("Price",   style="cyan",        width=8,  no_wrap=True)
    t.add_column("Market",  style="dim cyan",    width=8,  no_wrap=True)
    t.add_column("Saving",  style="green",       width=8,  no_wrap=True)
    t.add_column("Score",   style="bold",        width=7,  no_wrap=True)
    t.add_column("Buy!",    style="bold red",    width=5,  no_wrap=True)

    for i, item in enumerate(items, 1):
        score    = item.get("total_score", 0.0)
        buy_flag = "★" if item.get("buy_immediately") else ""
        t.add_row(
            str(i),
            (item.get("brand") or "?")[:16],
            (item.get("name")  or "?")[:28],
            _price_str(item.get("current_price")),
            _price_str(item.get("verified_market_price")),
            _saving_str(item.get("saving_pct")),
            Text(f"{score:.1f}", style=_score_colour(score)),
            buy_flag,
        )
    return t


def _build_price_drops_table(drops: list[dict[str, Any]]) -> Table:
    t = Table(title="Price Drops (24h)", show_header=True, header_style="bold yellow", expand=True)
    t.add_column("Brand",    width=14, no_wrap=True)
    t.add_column("Product",  width=24)
    t.add_column("Was",      style="dim",   width=8)
    t.add_column("Now",      style="cyan",  width=8)
    t.add_column("Drop",     style="green", width=7)
    t.add_column("Source",   style="dim",   width=12)

    for d in drops[:8]:
        t.add_row(
            (d.get("brand") or "?")[:14],
            (d.get("name")  or "?")[:24],
            _price_str(d.get("old_price")),
            _price_str(d.get("new_price")),
            _saving_str(d.get("drop_pct")),
            d.get("source", ""),
        )
    return t


def _build_new_arrivals_table(arrivals: list[dict[str, Any]]) -> Table:
    t = Table(title="New Arrivals (24h)", show_header=True, header_style="bold blue", expand=True)
    t.add_column("Brand",    width=14, no_wrap=True)
    t.add_column("Product",  width=24)
    t.add_column("Price",    style="cyan", width=8)
    t.add_column("Score",    width=7)
    t.add_column("Source",   style="dim",  width=12)

    for a in arrivals[:8]:
        score = a.get("total_score")
        t.add_row(
            (a.get("brand") or "?")[:14],
            (a.get("name")  or "?")[:24],
            _price_str(a.get("current_price")),
            Text(f"{score:.1f}", style=_score_colour(score)) if score else Text("N/A", style="dim"),
            a.get("source", ""),
        )
    return t


# ── Stats panel ───────────────────────────────────────────────────────────────

def _stats_panel(stats: dict[str, Any]) -> Panel:
    text = Text()
    text.append("Products tracked: ", style="dim")
    text.append(str(stats.get("total_products", 0)), style="bold white")
    text.append("  |  TK Maxx: ", style="dim")
    text.append(str(stats.get("tkmaxx", 0)), style="bold cyan")
    text.append("  |  Homesense: ", style="dim")
    text.append(str(stats.get("homesense", 0)), style="bold cyan")
    text.append("  |  Buy Now: ", style="dim")
    text.append(str(stats.get("buy_immediately", 0)), style="bold red")
    text.append("  |  Avg Score: ", style="dim")
    text.append(str(stats.get("avg_score", 0)), style="bold green")
    return Panel(text, title="[bold]Bargain Hunter Dashboard[/bold]", border_style="magenta")


# ── Public entry point ────────────────────────────────────────────────────────

def show_dashboard(db: Database) -> None:
    """Render the full terminal dashboard."""
    console.clear()

    stats        = db.stats()
    tkmaxx_top   = db.get_top_scores(source="tkmaxx",    limit=10, min_score=MIN_SCORE)
    home_top     = db.get_top_scores(source="homesense",  limit=10, min_score=MIN_SCORE)
    buy_now      = db.get_buy_immediately()
    price_drops  = db.get_price_drops(hours=24)
    new_arrivals = db.get_new_arrivals(hours=24)

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    console.print(_stats_panel(stats))
    console.print(f"[dim]Refreshed: {now_str}[/dim]\n")

    if buy_now:
        console.print(
            Panel(
                _build_deals_table(buy_now[:5], ""),
                title="[bold red]★  BUY IMMEDIATELY  ★[/bold red]",
                border_style="red",
            )
        )
        console.print()

    console.print(
        Columns([
            _build_deals_table(tkmaxx_top,  "TK Maxx Top 10"),
            _build_deals_table(home_top,    "Homesense Top 10"),
        ], equal=True)
    )
    console.print()

    if price_drops or new_arrivals:
        console.print(
            Columns([
                _build_price_drops_table(price_drops),
                _build_new_arrivals_table(new_arrivals),
            ], equal=True)
        )
