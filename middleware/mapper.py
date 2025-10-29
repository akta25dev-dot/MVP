"""
Mapping utilities to convert between database schema and blockchain format.
Maps kiosk_code -> store_id, under_supply_limit -> min_limit, etc.
"""

from typing import Dict, Any


def row_to_inventory(row: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert database row to inventory dict for blockchain processing.
    Maps:
    - kiosk_code -> store_id
    - under_supply_limit -> min_limit
    - over_supply_limit -> max_limit
    - Includes cost information for financial feasibility checks
    """
    return {
        "store_id": row["kiosk_code"],
        "sku": row["sku"],
        "quantity": int(row["quantity"]),
        "min_limit": int(row["under_supply_limit"]),
        "max_limit": int(row["over_supply_limit"]),
        "acquired_price": float(row.get("acquired_price", 0)),
        "suggested_selling_price": float(row.get("suggested_selling_price", 0)),
        "miscellaneous_cost": float(row.get("miscellaneous_cost", 0)),
    }
