"""Central configuration for the bargain hunter system."""

from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
DB_PATH = BASE_DIR / "database" / "bargains.db"
LOG_DIR = BASE_DIR / "logs"
REPORTS_DIR = BASE_DIR / "reports" / "output"

LOG_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# ── Scraping behaviour ───────────────────────────────────────────────────────
SCRAPER = {
    "headless": True,
    "slow_mo": 80,                 # ms between Playwright actions
    "page_timeout": 60_000,        # ms
    "scroll_pause": 2.5,           # seconds between scroll steps
    "max_scroll_attempts": 120,    # give up after N empty scrolls
    "retry_attempts": 3,
    "retry_delay": 5,              # seconds
    "rate_limit_min": 2.0,         # min seconds between requests
    "rate_limit_max": 5.0,         # max seconds between requests
    "max_products_per_category": 500,
    "user_agents": [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    ],
}

# ── TK Maxx ──────────────────────────────────────────────────────────────────
TKMAXX = {
    "base_url": "https://www.tkmaxx.com",
    "categories": {
        # Men's Clothing
        "mens_trainers":    "/uk/en/mens/footwear/trainers/cat/tkuk0810050000",
        "mens_shoes":       "/uk/en/mens/footwear/shoes/cat/tkuk0810010000",
        "mens_jackets":     "/uk/en/mens/clothing/jackets-and-coats/cat/tkuk0810030030",
        "mens_knitwear":    "/uk/en/mens/clothing/jumpers-and-knitwear/cat/tkuk0810030050",
        "mens_shirts":      "/uk/en/mens/clothing/shirts/cat/tkuk0810030060",
        "mens_polo_shirts": "/uk/en/mens/clothing/polo-shirts/cat/tkuk0810030070",
        "mens_t_shirts":    "/uk/en/mens/clothing/t-shirts-and-vests/cat/tkuk0810030080",
        "mens_jeans":       "/uk/en/mens/clothing/jeans/cat/tkuk0810030040",
        "mens_trousers":    "/uk/en/mens/clothing/trousers/cat/tkuk0810030090",
        "mens_clearance":   "/uk/en/mens/sale/cat/tkuk0810sale",
    },
}

# ── Homesense ─────────────────────────────────────────────────────────────────
HOMESENSE = {
    "base_url": "https://www.homesense.com",
    "categories": {
        # Home Office
        "desk_accessories": "/uk/en/home-office/desk-accessories/cat/hsuk0060010010",
        "storage":          "/uk/en/home-office/storage/cat/hsuk0060010020",
        "organisation":     "/uk/en/home-office/organisation/cat/hsuk0060010030",
        # Kitchen
        "cookware":         "/uk/en/kitchen/cookware/cat/hsuk0060020010",
        "knives":           "/uk/en/kitchen/knives/cat/hsuk0060020020",
        "appliances":       "/uk/en/kitchen/appliances/cat/hsuk0060020030",
        "coffee_equipment": "/uk/en/kitchen/coffee-equipment/cat/hsuk0060020040",
        # Garden
        "outdoor_furniture":"/uk/en/garden/outdoor-furniture/cat/hsuk0060030010",
        "garden_lighting":  "/uk/en/garden/lighting/cat/hsuk0060030020",
        "bbq_accessories":  "/uk/en/garden/bbq-accessories/cat/hsuk0060030030",
        "garden_storage":   "/uk/en/garden/storage/cat/hsuk0060030040",
        # Home Decor
        "lamps":            "/uk/en/home-decor/lamps/cat/hsuk0060040010",
        "mirrors":          "/uk/en/home-decor/mirrors/cat/hsuk0060040020",
        "wall_art":         "/uk/en/home-decor/wall-art/cat/hsuk0060040030",
        "seasonal_clearance":"/uk/en/home-decor/sale/cat/hsuk0060sale",
    },
}

# ── Price verification ────────────────────────────────────────────────────────
PRICE_VERIFICATION = {
    "retailers": [
        "johnlewis.com",
        "next.co.uk",
        "houseoffraser.co.uk",
        "selfridges.com",
        "endclothing.com",
        "flannels.com",
        "amazon.co.uk",
    ],
    "request_timeout": 15,          # seconds
    "min_price_sources": 2,         # need at least N prices for a valid median
    "cache_hours": 24,              # how long to trust cached market prices
}

# ── Scoring weights ───────────────────────────────────────────────────────────
SCORING = {
    "weights": {
        "savings":      0.40,
        "brand":        0.20,
        "style":        0.15,
        "review":       0.15,
        "availability": 0.10,
    },
    "buy_immediately": {
        "min_savings_pct": 60,
        "min_brand_score": 8,
        "min_style_score": 8,
    },
    "min_display_score": 6.0,
}

# ── Scheduling ────────────────────────────────────────────────────────────────
SCHEDULE = {
    "scrape_time":  "07:00",
    "report_time":  "08:00",
    "verify_time":  "07:30",
}

# ── Optional AI ───────────────────────────────────────────────────────────────
AI = {
    "enabled": False,           # set True + supply key to enable AI scoring
    "provider": "anthropic",    # "anthropic" | "openai"
    "model": "claude-haiku-4-5-20251001",
    "anthropic_api_key": "",    # or read from env ANTHROPIC_API_KEY
    "openai_api_key": "",       # or read from env OPENAI_API_KEY
}
