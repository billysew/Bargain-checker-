# Bargain Hunter – TK Maxx & Homesense

Automatically discovers genuinely exceptional bargains from UK TK Maxx and Homesense.

## What it does

- Scrapes product listings using Playwright (JavaScript-rendered, infinite scroll)
- Extracts brand, price, colour, sizes, and URLs for every product
- Verifies prices against John Lewis, Next, House of Fraser, END Clothing, Amazon UK and Google Shopping
- Ignores TK Maxx's own RRP labels (they are often inflated)
- Scores every product 0–10 on savings, brand, style, availability and review quality
- Flags **Buy Immediately** deals (60%+ saving on premium brands with timeless style)
- Tracks price history and detects drops and clearance events
- Generates a daily Markdown report and a Rich terminal dashboard

---

## Installation

### 1. Prerequisites

- Python 3.12+
- pip

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
.venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Playwright browsers

```bash
playwright install chromium
playwright install-deps chromium   # Linux only
```

---

## Usage

All commands are run from inside the `bargain-hunter/` directory.

### Scrape products

```bash
# Both sites
python main.py scrape --source all

# TK Maxx only
python main.py scrape --source tkmaxx

# Homesense only
python main.py scrape --source homesense
```

### Verify market prices

```bash
python main.py verify
```

### Score products

```bash
python main.py score
```

### Generate today's report

```bash
python main.py report
```

Report is saved to `reports/output/bargains_YYYY-MM-DD.md`.

### Open the terminal dashboard

```bash
python main.py dashboard
```

### Run the full pipeline in one shot

```bash
python main.py run-all
```

### Run on a daily schedule

```bash
python main.py schedule
```

Runs automatically at:
- **07:00** – Scrape
- **07:30** – Verify prices
- **08:00** – Score + generate report

---

## Project structure

```
bargain-hunter/
├── config/
│   ├── settings.py          # All tuneable parameters
│   ├── brands.py            # Brand scores and aliases
│   └── style_rules.py       # Timeless vs trend keyword rules
├── database/
│   ├── schema.sql           # SQLite schema
│   └── db.py                # Database access layer
├── scraper/
│   ├── base_scraper.py      # Playwright base (scroll, retry, rate limit)
│   ├── tkmaxx_scraper.py    # TK Maxx scraper
│   ├── homesense_scraper.py # Homesense scraper
│   └── product_extractor.py # DOM extraction utilities
├── pricing/
│   ├── market_verifier.py   # Real price verification across UK retailers
│   └── scorer.py            # Bargain scoring engine
├── reports/
│   ├── generator.py         # Markdown report builder
│   ├── dashboard.py         # Rich terminal dashboard
│   └── output/              # Generated reports (git-ignored)
├── logs/                    # Daily log files (git-ignored)
├── tests/
│   ├── test_scorer.py
│   ├── test_db.py
│   └── test_extractor.py
├── main.py                  # Typer CLI entry point
└── requirements.txt
```

---

## Scoring system

| Component       | Weight | What it measures |
|-----------------|--------|-----------------|
| Savings         | 40%    | % discount vs verified market price |
| Brand           | 20%    | Premium brand desirability |
| Style           | 15%    | Timeless vs trend-driven |
| Reviews         | 15%    | Quality signals (brand proxy) |
| Availability    | 10%    | Number of sizes in stock |

### Score scale

| Score  | Meaning |
|--------|---------|
| 10     | Exceptional – buy immediately |
| 8–9    | Strong bargain |
| 6–7    | Good value |
| < 6    | Ignored in reports |

### Buy Immediately criteria

All three must be true:
- Saving ≥ 60% vs verified market price
- Brand score ≥ 8/10
- Style score ≥ 8/10

---

## Configuration

Edit `config/settings.py` to change:
- Scraper speed / delays
- Category URLs
- Maximum products per category
- Scoring weights and Buy Immediately thresholds
- Schedule times

Edit `config/brands.py` to add or adjust brand scores.

Edit `config/style_rules.py` to add timeless / trend keywords.

---

## Running tests

```bash
pytest tests/ -v --tb=short
```

With coverage:

```bash
pytest tests/ --cov=. --cov-report=term-missing
```

---

## Notes on price verification

The system searches live UK retailer pages. This requires outbound HTTP access and
respects a polite rate limit between requests. If a retailer blocks the scraper,
that source is silently skipped and the median is computed from remaining sources.
A minimum of 2 price sources is required for a verified market price to be recorded.

TK Maxx's own stated RRP is stored separately (`original_rrp`) but is **never**
used in savings calculations.

---

## Optional AI scoring

Set `AI.enabled = True` in `config/settings.py` and supply your API key.
When enabled, the review scorer will call the Anthropic or OpenAI API to produce
richer style and quality assessments.
