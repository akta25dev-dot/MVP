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

    seed_data = [
        ("KIOSK001", "SKU001", 150, 100, 20),
        ("KIOSK001", "SKU002", 88, 70, 15),
        ("KIOSK001", "SKU003", 45, 50, 10),
        ("KIOSK002", "SKU001", 8, 50, 10),
        ("KIOSK002", "SKU003", 12, 50, 15),
        ("KIOSK002", "SKU004", 35, 40, 12),
        ("KIOSK003", "SKU002", 120, 80, 20),
        ("KIOSK003", "SKU004", 5, 30, 8),
        ("KIOSK003", "SKU001", 30, 50, 10),
        ("KIOSK001", "SKU005", 200, 90, 18),
        ("KIOSK002", "SKU005", 2, 40, 12),
    ]

    c.executemany(
        "INSERT INTO inventory (kiosk_code, sku, quantity, over_supply_limit, under_supply_limit) VALUES (?, ?, ?, ?, ?)",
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
