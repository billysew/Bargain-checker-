-- Bargain Hunter – SQLite schema
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ── Products ─────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS products (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      TEXT    NOT NULL,          -- retailer's own ID / SKU
    source          TEXT    NOT NULL,          -- 'tkmaxx' | 'homesense'
    brand           TEXT    NOT NULL DEFAULT '',
    name            TEXT    NOT NULL,
    category        TEXT    NOT NULL DEFAULT '',
    url             TEXT    NOT NULL,
    colour          TEXT    DEFAULT '',
    sizes_available TEXT    DEFAULT '',        -- JSON array stored as text
    current_price   REAL    NOT NULL,
    original_rrp    REAL    DEFAULT NULL,      -- TK Maxx stated RRP (untrusted)
    first_seen      TEXT    NOT NULL,          -- ISO-8601
    last_seen       TEXT    NOT NULL,
    in_stock        INTEGER NOT NULL DEFAULT 1,
    UNIQUE(product_id, source)
);

-- ── Price history ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS price_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id  TEXT    NOT NULL,
    source      TEXT    NOT NULL,
    price       REAL    NOT NULL,
    recorded_at TEXT    NOT NULL,              -- ISO-8601
    FOREIGN KEY (product_id, source) REFERENCES products(product_id, source)
);

-- ── Verified market prices ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS market_prices (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      TEXT    NOT NULL,
    source          TEXT    NOT NULL,
    retailer        TEXT    NOT NULL,
    price           REAL    NOT NULL,
    url             TEXT    DEFAULT '',
    verified_at     TEXT    NOT NULL,
    UNIQUE(product_id, source, retailer)
);

-- ── Bargain scores ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS bargain_scores (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id          TEXT    NOT NULL,
    source              TEXT    NOT NULL,
    total_score         REAL    NOT NULL,
    savings_score       REAL    DEFAULT 0,
    brand_score         REAL    DEFAULT 0,
    style_score         REAL    DEFAULT 0,
    review_score        REAL    DEFAULT 0,
    availability_score  REAL    DEFAULT 0,
    verified_market_price REAL  DEFAULT NULL,
    saving_pct          REAL    DEFAULT NULL,
    buy_immediately     INTEGER NOT NULL DEFAULT 0,
    scored_at           TEXT    NOT NULL,
    UNIQUE(product_id, source)
);

-- ── Daily reports ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS daily_reports (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    report_date TEXT    NOT NULL UNIQUE,       -- YYYY-MM-DD
    file_path   TEXT    NOT NULL,
    created_at  TEXT    NOT NULL
);

-- ── Indexes ───────────────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_products_source      ON products(source);
CREATE INDEX IF NOT EXISTS idx_products_brand       ON products(brand);
CREATE INDEX IF NOT EXISTS idx_products_last_seen   ON products(last_seen);
CREATE INDEX IF NOT EXISTS idx_price_history_pid    ON price_history(product_id, source);
CREATE INDEX IF NOT EXISTS idx_market_prices_pid    ON market_prices(product_id, source);
CREATE INDEX IF NOT EXISTS idx_scores_total         ON bargain_scores(total_score DESC);
CREATE INDEX IF NOT EXISTS idx_scores_buy_imm       ON bargain_scores(buy_immediately);
