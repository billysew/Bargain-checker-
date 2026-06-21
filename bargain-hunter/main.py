#!/usr/bin/env python3
"""
Bargain Hunter – CLI entry point.

Usage examples:
  python main.py scrape --source tkmaxx
  python main.py scrape --source all
  python main.py verify
  python main.py score
  python main.py report
  python main.py dashboard
  python main.py run-all
  python main.py schedule
"""

from __future__ import annotations

import logging
import sys
import time
from datetime import date
from pathlib import Path
from typing import Optional

import schedule
import typer
from rich.console import Console
from rich.logging import RichHandler

from config.settings import LOG_DIR, SCHEDULE, SCORING
from database.db import Database

app     = typer.Typer(help="TK Maxx & Homesense Bargain Hunter", add_completion=False)
console = Console()


# ── Logging setup ─────────────────────────────────────────────────────────────

def _setup_logging(verbose: bool = False) -> None:
    level    = logging.DEBUG if verbose else logging.INFO
    log_file = LOG_DIR / f"bargain-hunter-{date.today()}.log"
    LOG_DIR.mkdir(exist_ok=True)

    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[
            RichHandler(rich_tracebacks=True, show_path=False),
            logging.FileHandler(log_file, encoding="utf-8"),
        ],
    )


# ── Commands ──────────────────────────────────────────────────────────────────

@app.command()
def scrape(
    source: str = typer.Option("all", help="'tkmaxx', 'homesense', or 'all'"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Scrape products from TK Maxx and/or Homesense."""
    _setup_logging(verbose)
    log = logging.getLogger(__name__)
    db  = Database()

    from scraper.tkmaxx_scraper    import TKMaxxScraper
    from scraper.homesense_scraper import HomesenseScraper

    sources_to_run: list[str] = (
        ["tkmaxx", "homesense"] if source == "all" else [source]
    )

    for src in sources_to_run:
        console.rule(f"[bold cyan]Scraping {src.upper()}")
        Scraper = TKMaxxScraper if src == "tkmaxx" else HomesenseScraper
        try:
            with Scraper() as scraper:
                products = scraper.run()

            seen_ids: list[str] = []
            for product in products:
                db.upsert_product(product)
                seen_ids.append(product["product_id"])

            db.mark_unseen_as_out_of_stock(src, seen_ids)
            console.print(f"[green]✓[/green] {src}: {len(products)} products saved")
            log.info("%s scrape complete: %d products", src, len(products))
        except Exception as exc:
            console.print(f"[red]✗[/red] {src} scrape failed: {exc}")
            log.error("%s scrape failed", src, exc_info=True)


@app.command()
def verify(
    source: Optional[str] = typer.Option(None, help="Filter by source"),
    limit: int = typer.Option(200, help="Max products to verify"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Verify product prices against real UK retailers."""
    _setup_logging(verbose)
    log = logging.getLogger(__name__)
    db  = Database()

    from pricing.market_verifier import get_market_price

    products = db.get_products(source=source, in_stock_only=True)[:limit]
    console.print(f"Verifying {len(products)} products against UK retailers...")

    for i, product in enumerate(products, 1):
        pid   = product["product_id"]
        src   = product["source"]
        brand = product.get("brand", "")
        name  = product.get("name",  "")

        try:
            result = get_market_price(brand, name)
            mp     = result.get("median_price")

            if mp:
                db.upsert_market_price(pid, src, "verified_median", mp)
                for entry in result.get("sources", []):
                    if entry.get("price"):
                        db.upsert_market_price(pid, src, entry["retailer"], entry["price"])

            status = f"£{mp:.2f}" if mp else "no price found"
            console.print(f"[{i}/{len(products)}] {brand} {name[:30]} → {status}")
            log.debug("Verified %s %s: %s", brand, name, status)

        except Exception as exc:
            console.print(f"[red]Error verifying {brand} {name}: {exc}[/red]")
            log.warning("Verify error for %s: %s", pid, exc)

    console.print("[green]✓ Verification complete[/green]")


@app.command()
def score(
    source: Optional[str] = typer.Option(None),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Score all products and flag 'Buy Immediately' deals."""
    _setup_logging(verbose)
    db = Database()

    from pricing.scorer import compute_score

    products = db.get_products(source=source, in_stock_only=True)
    console.print(f"Scoring {len(products)} products...")

    buy_count = 0
    for product in products:
        pid = product["product_id"]
        src = product["source"]

        # Fetch best verified price
        market_rows = db.get_market_prices(pid, src)
        mp: Optional[float] = None
        if market_rows:
            # Prefer the "verified_median" entry; fall back to min of known prices
            for row in market_rows:
                if row["retailer"] == "verified_median":
                    mp = row["price"]
                    break
            if mp is None:
                prices = [r["price"] for r in market_rows if r.get("price")]
                if prices:
                    import statistics
                    mp = statistics.median(prices)

        score_dict = compute_score(product, mp)
        db.upsert_score(score_dict)

        if score_dict["buy_immediately"]:
            buy_count += 1

    console.print(f"[green]✓ Scored {len(products)} products | {buy_count} Buy Immediately deals[/green]")


@app.command()
def report(
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Generate today's markdown bargain report."""
    _setup_logging(verbose)
    db = Database()

    from reports.generator import generate_report

    path = generate_report(db)
    console.print(f"[green]✓ Report saved:[/green] {path}")


@app.command()
def dashboard(
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Display the live Rich terminal dashboard."""
    _setup_logging(verbose)
    db = Database()

    from reports.dashboard import show_dashboard
    show_dashboard(db)


@app.command(name="run-all")
def run_all(
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Full pipeline: scrape → verify → score → report."""
    _setup_logging(verbose)
    console.rule("[bold]Bargain Hunter – Full Pipeline Run")

    ctx = typer.Context(run_all)
    scrape.callback(source="all", verbose=verbose)
    verify.callback(source=None, limit=200, verbose=verbose)
    score.callback(source=None, verbose=verbose)
    report.callback(verbose=verbose)

    console.rule("[bold green]Pipeline complete")


@app.command(name="schedule")
def run_schedule(
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Run on a daily schedule (scrape at 07:00, verify 07:30, report 08:00)."""
    _setup_logging(verbose)
    log = logging.getLogger(__name__)

    def _run_scrape() -> None:
        log.info("Scheduled scrape starting")
        scrape.callback(source="all", verbose=verbose)

    def _run_verify() -> None:
        log.info("Scheduled verification starting")
        verify.callback(source=None, limit=300, verbose=verbose)

    def _run_score_report() -> None:
        log.info("Scheduled score + report starting")
        score.callback(source=None, verbose=verbose)
        report.callback(verbose=verbose)

    schedule.every().day.at(SCHEDULE["scrape_time"]).do(_run_scrape)
    schedule.every().day.at(SCHEDULE["verify_time"]).do(_run_verify)
    schedule.every().day.at(SCHEDULE["report_time"]).do(_run_score_report)

    console.print(
        f"[bold]Scheduler running[/bold]\n"
        f"  Scrape:  {SCHEDULE['scrape_time']}\n"
        f"  Verify:  {SCHEDULE['verify_time']}\n"
        f"  Report:  {SCHEDULE['report_time']}\n"
        f"Press Ctrl+C to stop."
    )

    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    app()
