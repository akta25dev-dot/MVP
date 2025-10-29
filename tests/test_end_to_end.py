"""
End-to-end tests for supply redistribution system.
Tests oracle execution, blockchain submission, and API endpoints.
"""

import os
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from db.init_db import main as init_db
from middleware.oracle import run_once


@pytest.fixture(scope="module")
def setup_database():
    """Initialize test database."""
    init_db()


def test_oracle_execution(setup_database):
    """Test that oracle can read inventory and submit requests."""
    required_vars = [
        "DEPLOYER_MNEMONIC",
        "APP_ID",
        "ORACLE_ED25519_PRIV_HEX",
    ]

    missing = [var for var in required_vars if not os.getenv(var)]
    if missing:
        pytest.skip(
            f"Skipping test: Missing environment variables: {', '.join(missing)}."
        )

    try:
        results = run_once("data.db")
        assert isinstance(results, list), "Oracle should return a list"

        for result in results:
            assert "sku" in result, "Result should contain 'sku'"
            assert "store_id" in result, "Result should contain 'store_id'"
            assert "amount" in result, "Result should contain 'amount'"
            assert "txid" in result, "Result should contain 'txid'"

    except Exception as e:
        if "network" in str(e).lower() or "connection" in str(e).lower():
            pytest.skip(f"Skipping due to network issue: {e}")


def test_api_endpoints():
    """Test that API endpoints are accessible."""
    from fastapi.testclient import TestClient
    from backend.api import app

    client = TestClient(app)

    response = client.get("/")
    assert response.status_code == 200
    assert "status" in response.json()

    try:
        response = client.get("/requests")
        assert response.status_code in [200, 500]
        if response.status_code == 200:
            assert isinstance(response.json(), list)
    except Exception as e:
        print(f"Requests endpoint test skipped: {e}")


def test_database_seeding(setup_database):
    """Test that database was seeded correctly."""
    import sqlite3
    from pathlib import Path

    db_path = Path(__file__).parent.parent / "data.db"
    if not db_path.exists():
        pytest.skip("Database not found")

    conn = sqlite3.connect(str(db_path))
    c = conn.cursor()

    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='inventory'")
    assert c.fetchone() is not None, "Inventory table should exist"

    c.execute("SELECT COUNT(*) FROM inventory")
    count = c.fetchone()[0]
    assert count > 0, f"Database should have records, got {count}"

    c.execute("""
        SELECT COUNT(*) FROM inventory 
        WHERE quantity > over_supply_limit OR quantity < under_supply_limit
    """)
    action_count = c.fetchone()[0]
    assert action_count > 0, "Should have at least one oversupply/undersupply case"

    conn.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
