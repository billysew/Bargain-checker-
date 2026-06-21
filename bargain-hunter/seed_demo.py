#!/usr/bin/env python3
"""Seed the database with realistic demo products so the UI can be shown."""

import sys
sys.path.insert(0, ".")

from database.db import Database
from pricing.scorer import compute_score

db = Database()

DEMO_PRODUCTS = [
    # ── TK Maxx – BUY IMMEDIATELY candidates ────────────────────────────────
    {
        "product_id": "TK001",
        "source": "tkmaxx",
        "brand": "Ralph Lauren",
        "name": "Classic Fit Polo Shirt",
        "category": "mens_polo_shirts",
        "url": "https://www.tkmaxx.com/uk/en/mens/polo/p/TK001",
        "colour": "Navy",
        "sizes_available": ["S", "M", "L", "XL", "XXL"],
        "current_price": 29.99,
        "original_rrp": 95.00,
    },
    {
        "product_id": "TK002",
        "source": "tkmaxx",
        "brand": "Barbour",
        "name": "Bedale Waxed Jacket",
        "category": "mens_jackets",
        "url": "https://www.tkmaxx.com/uk/en/mens/jackets/p/TK002",
        "colour": "Olive",
        "sizes_available": ["S", "M", "L", "XL"],
        "current_price": 89.99,
        "original_rrp": 269.00,
    },
    {
        "product_id": "TK003",
        "source": "tkmaxx",
        "brand": "New Balance",
        "name": "327 Retro Runner Trainers",
        "category": "mens_trainers",
        "url": "https://www.tkmaxx.com/uk/en/mens/trainers/p/TK003",
        "colour": "White/Grey",
        "sizes_available": ["7", "8", "9", "10", "11"],
        "current_price": 44.99,
        "original_rrp": 110.00,
    },
    # ── Strong bargains ───────────────────────────────────────────────────────
    {
        "product_id": "TK004",
        "source": "tkmaxx",
        "brand": "Gant",
        "name": "Rugger Cotton Polo",
        "category": "mens_polo_shirts",
        "url": "https://www.tkmaxx.com/uk/en/mens/polo/p/TK004",
        "colour": "Cream",
        "sizes_available": ["M", "L", "XL"],
        "current_price": 34.99,
        "original_rrp": 80.00,
    },
    {
        "product_id": "TK005",
        "source": "tkmaxx",
        "brand": "Tommy Hilfiger",
        "name": "Slim Chino Trousers",
        "category": "mens_trousers",
        "url": "https://www.tkmaxx.com/uk/en/mens/trousers/p/TK005",
        "colour": "Stone",
        "sizes_available": ["30x32", "32x32", "34x32", "36x32"],
        "current_price": 39.99,
        "original_rrp": 90.00,
    },
    {
        "product_id": "TK006",
        "source": "tkmaxx",
        "brand": "Boss",
        "name": "Merino Crew Neck Jumper",
        "category": "mens_knitwear",
        "url": "https://www.tkmaxx.com/uk/en/mens/knitwear/p/TK006",
        "colour": "Charcoal",
        "sizes_available": ["S", "M", "L"],
        "current_price": 59.99,
        "original_rrp": 149.00,
    },
    {
        "product_id": "TK007",
        "source": "tkmaxx",
        "brand": "Asics",
        "name": "Gel-Kayano 30 Running Shoe",
        "category": "mens_trainers",
        "url": "https://www.tkmaxx.com/uk/en/mens/trainers/p/TK007",
        "colour": "Black",
        "sizes_available": ["8", "9", "10", "11"],
        "current_price": 69.99,
        "original_rrp": 150.00,
    },
    {
        "product_id": "TK008",
        "source": "tkmaxx",
        "brand": "Levi's",
        "name": "501 Original Straight Jeans",
        "category": "mens_jeans",
        "url": "https://www.tkmaxx.com/uk/en/mens/jeans/p/TK008",
        "colour": "Mid Blue",
        "sizes_available": ["30x30", "32x30", "32x32", "34x32"],
        "current_price": 35.00,
        "original_rrp": 80.00,
    },
    {
        "product_id": "TK009",
        "source": "tkmaxx",
        "brand": "Lacoste",
        "name": "Regular Fit Oxford Shirt",
        "category": "mens_shirts",
        "url": "https://www.tkmaxx.com/uk/en/mens/shirts/p/TK009",
        "colour": "White",
        "sizes_available": ["M", "L", "XL"],
        "current_price": 44.99,
        "original_rrp": 105.00,
    },
    {
        "product_id": "TK010",
        "source": "tkmaxx",
        "brand": "Fred Perry",
        "name": "Twin Tipped T-Shirt",
        "category": "mens_t_shirts",
        "url": "https://www.tkmaxx.com/uk/en/mens/t-shirts/p/TK010",
        "colour": "Grey",
        "sizes_available": ["S", "M", "L", "XL"],
        "current_price": 29.99,
        "original_rrp": 65.00,
    },
    {
        "product_id": "TK011",
        "source": "tkmaxx",
        "brand": "Calvin Klein",
        "name": "Slim Fit Wool Blend Blazer",
        "category": "mens_clearance",
        "url": "https://www.tkmaxx.com/uk/en/mens/clearance/p/TK011",
        "colour": "Navy",
        "sizes_available": ["40R", "42R", "44R"],
        "current_price": 79.99,
        "original_rrp": 220.00,
    },
    {
        "product_id": "TK012",
        "source": "tkmaxx",
        "brand": "AllSaints",
        "name": "Ramskull Crew Neck Jumper",
        "category": "mens_knitwear",
        "url": "https://www.tkmaxx.com/uk/en/mens/knitwear/p/TK012",
        "colour": "Navy",
        "sizes_available": ["S", "M"],
        "current_price": 49.99,
        "original_rrp": 120.00,
    },
    # ── Homesense – BUY IMMEDIATELY candidates ───────────────────────────────
    {
        "product_id": "HS001",
        "source": "homesense",
        "brand": "Le Creuset",
        "name": "Cast Iron Round Casserole 24cm",
        "category": "cookware",
        "url": "https://www.homesense.com/uk/en/kitchen/cookware/p/HS001",
        "colour": "Marseille Blue",
        "sizes_available": ["24cm"],
        "current_price": 89.99,
        "original_rrp": 270.00,
    },
    {
        "product_id": "HS002",
        "source": "homesense",
        "brand": "Ninja",
        "name": "Foodi 9-in-1 Pressure Cooker & Air Fryer",
        "category": "appliances",
        "url": "https://www.homesense.com/uk/en/kitchen/appliances/p/HS002",
        "colour": "Black",
        "sizes_available": [],
        "current_price": 99.99,
        "original_rrp": 249.99,
    },
    {
        "product_id": "HS003",
        "source": "homesense",
        "brand": "Weber",
        "name": "Compact Kettle Charcoal BBQ 47cm",
        "category": "bbq_accessories",
        "url": "https://www.homesense.com/uk/en/garden/bbq/p/HS003",
        "colour": "Black",
        "sizes_available": [],
        "current_price": 69.99,
        "original_rrp": 179.00,
    },
    {
        "product_id": "HS004",
        "source": "homesense",
        "brand": "Yeti",
        "name": "Rambler 30oz Travel Mug",
        "category": "coffee_equipment",
        "url": "https://www.homesense.com/uk/en/kitchen/coffee/p/HS004",
        "colour": "Stainless Steel",
        "sizes_available": ["30oz"],
        "current_price": 24.99,
        "original_rrp": 60.00,
    },
    # ── More Homesense ────────────────────────────────────────────────────────
    {
        "product_id": "HS005",
        "source": "homesense",
        "brand": "Wüsthof",
        "name": "Classic Ikon Chef's Knife 20cm",
        "category": "knives",
        "url": "https://www.homesense.com/uk/en/kitchen/knives/p/HS005",
        "colour": "Silver/Black",
        "sizes_available": ["20cm"],
        "current_price": 69.99,
        "original_rrp": 170.00,
    },
    {
        "product_id": "HS006",
        "source": "homesense",
        "brand": "Joseph Joseph",
        "name": "Nest 9 Plus Mixing Bowl Set",
        "category": "cookware",
        "url": "https://www.homesense.com/uk/en/kitchen/p/HS006",
        "colour": "Multicolour",
        "sizes_available": [],
        "current_price": 34.99,
        "original_rrp": 70.00,
    },
    {
        "product_id": "HS007",
        "source": "homesense",
        "brand": "Stanley",
        "name": "Classic Legendary Bottle 1L",
        "category": "coffee_equipment",
        "url": "https://www.homesense.com/uk/en/kitchen/coffee/p/HS007",
        "colour": "Hammertone Green",
        "sizes_available": ["1L"],
        "current_price": 29.99,
        "original_rrp": 65.00,
    },
    {
        "product_id": "HS008",
        "source": "homesense",
        "brand": "Brabantia",
        "name": "Bo Touch Bin 60L Dual Compartment",
        "category": "storage",
        "url": "https://www.homesense.com/uk/en/home-office/storage/p/HS008",
        "colour": "Platinum",
        "sizes_available": [],
        "current_price": 49.99,
        "original_rrp": 110.00,
    },
    {
        "product_id": "HS009",
        "source": "homesense",
        "brand": "De'Longhi",
        "name": "Magnifica Evo Bean-to-Cup Coffee Machine",
        "category": "coffee_equipment",
        "url": "https://www.homesense.com/uk/en/kitchen/coffee/p/HS009",
        "colour": "Silver",
        "sizes_available": [],
        "current_price": 299.99,
        "original_rrp": 599.99,
    },
    {
        "product_id": "HS010",
        "source": "homesense",
        "brand": "KitchenAid",
        "name": "Artisan Stand Mixer 4.8L",
        "category": "appliances",
        "url": "https://www.homesense.com/uk/en/kitchen/appliances/p/HS010",
        "colour": "Empire Red",
        "sizes_available": [],
        "current_price": 299.99,
        "original_rrp": 649.00,
    },
]

# Verified market prices (what the item actually sells for at UK retailers)
MARKET_PRICES = {
    "TK001": 90.00,   # Ralph Lauren polo – JL has it at £90
    "TK002": 259.00,  # Barbour Bedale – brand site £269, HoF £259
    "TK003": 110.00,  # NB 327 – £110 at JD / NB site
    "TK004": 75.00,   # Gant rugger
    "TK005": 90.00,   # Tommy chinos
    "TK006": 145.00,  # Boss merino
    "TK007": 148.00,  # Asics Kayano
    "TK008": 75.00,   # Levi's 501
    "TK009": 100.00,  # Lacoste shirt
    "TK010": 60.00,   # Fred Perry tee
    "TK011": 210.00,  # CK blazer
    "TK012": 115.00,  # AllSaints
    "HS001": 265.00,  # Le Creuset casserole
    "HS002": 249.00,  # Ninja Foodi
    "HS003": 175.00,  # Weber kettle
    "HS004": 58.00,   # Yeti mug
    "HS005": 165.00,  # Wüsthof chef knife
    "HS006": 68.00,   # Joseph Joseph
    "HS007": 62.00,   # Stanley bottle
    "HS008": 108.00,  # Brabantia bin
    "HS009": 579.00,  # De'Longhi Magnifica
    "HS010": 629.00,  # KitchenAid
}

print("Seeding products...")
for p in DEMO_PRODUCTS:
    db.upsert_product(p)

print("Adding market prices...")
for pid, price in MARKET_PRICES.items():
    src = "tkmaxx" if pid.startswith("TK") else "homesense"
    db.upsert_market_price(pid, src, "verified_median", price)

print("Scoring all products...")
import statistics as stats_mod

for p in DEMO_PRODUCTS:
    pid = p["product_id"]
    src = p["source"]
    mp  = MARKET_PRICES.get(pid)
    s   = compute_score(p, mp)
    db.upsert_score(s)

s = db.stats()
print(f"\nDatabase seeded:")
print(f"  Products:       {s['total_products']}")
print(f"  TK Maxx:        {s['tkmaxx']}")
print(f"  Homesense:      {s['homesense']}")
print(f"  Buy Immediately:{s['buy_immediately']}")
print(f"  Avg Score:      {s['avg_score']}")
print("\nDone. Run: python main.py dashboard")
