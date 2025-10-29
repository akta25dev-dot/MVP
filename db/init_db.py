"""
Initialize SQLite database with inventory schema matching akta-mmi structure.
Seeds with test data across 3 stores with oversupply and undersupply cases.
"""

import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data.db"


def init_db(db_path: str = str(DB_PATH)) -> None:
    """Create database and tables if they don't exist."""
    conn = sqlite3.connect(db_path)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS inventory(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kiosk_code TEXT NOT NULL,
            sku TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            over_supply_limit INTEGER NOT NULL,
            under_supply_limit INTEGER NOT NULL,
            acquired_price NUMERIC DEFAULT 0,
            suggested_selling_price NUMERIC DEFAULT 0,
            miscellaneous_cost NUMERIC DEFAULT 0,
            last_checked DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(kiosk_code, sku)
        )
    """)

    conn.commit()
    return conn


def seed_db(conn: sqlite3.Connection) -> None:
    """Seed database with test data across 3 stores."""
    c = conn.cursor()
    c.execute("DELETE FROM inventory")

    # Seed data format: (kiosk_code, sku, quantity, over_supply_limit, under_supply_limit,
    #                   acquired_price, suggested_selling_price, miscellaneous_cost)
    seed_data = [
        # KIOSK001 items
        (
            "KIOSK001",
            "SKU001",
            150,
            100,
            20,
            50.0,
            60.0,
            2600.0,
        ),  # Loss: (50*60) - (50*50) - 2600 = 3000 - 2500 - 2600 = -2100 (SKIP redistribution)
        (
            "KIOSK001",
            "SKU002",
            88,
            70,
            15,
            30.0,
            45.0,
            50.0,
        ),  # Profitable: (18*45) - (18*30) - 50 = 810 - 540 - 50 = 220 (WILL redistribute)
        (
            "KIOSK001",
            "SKU003",
            45,
            50,
            10,
            25.0,
            30.0,
            20.0,
        ),  # Within limits - no action
        (
            "KIOSK001",
            "SKU005",
            200,
            90,
            18,
            35.0,
            50.0,
            200.0,
        ),  # Profitable: (110*50) - (110*35) - 200 = 5500 - 3850 - 200 = 1450 (WILL redistribute)
        # KIOSK002 items
        (
            "KIOSK002",
            "SKU001",
            8,
            50,
            10,
            50.0,
            60.0,
            30.0,
        ),  # Undersupply: will request (42 units needed)
        (
            "KIOSK002",
            "SKU003",
            12,
            50,
            15,
            25.0,
            30.0,
            25.0,
        ),  # Undersupply: will request (3 units needed)
        (
            "KIOSK002",
            "SKU004",
            35,
            40,
            12,
            20.0,
            25.0,
            15.0,
        ),  # Within limits - no action
        (
            "KIOSK002",
            "SKU005",
            2,
            40,
            12,
            35.0,
            50.0,
            30.0,
        ),  # Undersupply: will request (10 units needed)
        # KIOSK003 items
        (
            "KIOSK003",
            "SKU002",
            120,
            80,
            20,
            40.0,
            55.0,
            150.0,
        ),  # Profitable: (40*55) - (40*40) - 150 = 2200 - 1600 - 150 = 450 (WILL redistribute)
        (
            "KIOSK003",
            "SKU004",
            5,
            30,
            8,
            15.0,
            18.0,
            10.0,
        ),  # Undersupply: will request (3 units needed)
        (
            "KIOSK003",
            "SKU001",
            30,
            50,
            10,
            50.0,
            60.0,
            30.0,
        ),  # Within limits - no action
    ]

    c.executemany(
        "INSERT INTO inventory (kiosk_code, sku, quantity, over_supply_limit, under_supply_limit, acquired_price, suggested_selling_price, miscellaneous_cost) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        seed_data,
    )

    conn.commit()
    print(f"Seeded {len(seed_data)} inventory records")


def main():
    """Main entry point: initialize and seed database."""
    print(f"Initializing database at {DB_PATH}")

    if DB_PATH.exists():
        os.remove(DB_PATH)
        print("Removed existing database")

    conn = init_db()
    seed_db(conn)

    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM inventory")
    count = c.fetchone()[0]
    print(f"Database initialized with {count} records")

    c.execute("""
        SELECT 
            kiosk_code,
            COUNT(*) as item_count,
            SUM(CASE WHEN quantity > over_supply_limit THEN 1 ELSE 0 END) as oversupply_count,
            SUM(CASE WHEN quantity < under_supply_limit THEN 1 ELSE 0 END) as undersupply_count
        FROM inventory
        GROUP BY kiosk_code
    """)

    print("\nInventory Summary:")
    print("-" * 60)
    for row in c.fetchall():
        kiosk, total, over, under = row
        print(f"{kiosk}: {total} items - {over} oversupply, {under} undersupply")

    conn.close()
    print(f"\nDatabase ready at: {DB_PATH.absolute()}")


if __name__ == "__main__":
    main()
