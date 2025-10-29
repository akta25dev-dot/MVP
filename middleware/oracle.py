"""
Oracle middleware that reads inventory and produces signed redistribution requests.
Monitors inventory levels and creates blockchain transactions for oversupply/undersupply.

Financial Feasibility:
- For oversupply (redistribution out): Only creates requests when financially viable
  - Calculates: Net Profit = (Expected Revenue) - (Original Cost + Miscellaneous Cost)
  - Only redistributes if Net Profit >= 0 (break-even or profitable, avoiding losses)
- For undersupply (request in): Always creates requests (receiving is typically beneficial)
"""

import os
import time
import hashlib
from typing import List, Dict, Optional
from pathlib import Path
import sqlite3

from nacl.signing import SigningKey
from nacl.encoding import HexEncoder
from algosdk import mnemonic, account
from algosdk.v2client import algod
from beaker.client import ApplicationClient
from dotenv import load_dotenv

import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from contracts.supply_app import SupplyApp

from .mapper import row_to_inventory

load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env.local")


def get_algod_client(address: str) -> algod.AlgodClient:
    """Create and return AlgodClient instance."""
    return algod.AlgodClient("", address, headers={"User-Agent": "algokit-lora-oracle"})


def wait_for_confirmation_with_retry(
    client: algod.AlgodClient, txid: str, timeout_rounds: int = 10, max_retries: int = 3
) -> Dict:
    """Wait for transaction confirmation with exponential backoff retry."""
    from algosdk.transaction import wait_for_confirmation

    last_error = None
    for attempt in range(max_retries):
        try:
            result = wait_for_confirmation(client, txid, timeout_rounds)
            return result
        except Exception as e:
            last_error = e
            if attempt < max_retries - 1:
                wait_time = 2**attempt
                print(f"Attempt {attempt + 1} failed, retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                raise Exception(f"Failed after {max_retries} attempts: {last_error}")
    raise Exception(f"Unexpected error: {last_error}")


def build_canonical_message(sku: str, store_id: str, qty: int, nonce: int) -> bytes:
    """Build canonical message bytes for signing."""
    separator = b"|"
    qty_bytes = qty.to_bytes(8, byteorder="big", signed=False)
    nonce_bytes = nonce.to_bytes(8, byteorder="big", signed=False)

    message = (
        sku.encode("utf-8")
        + separator
        + store_id.encode("utf-8")
        + separator
        + qty_bytes
        + separator
        + nonce_bytes
    )
    return hashlib.sha256(message).digest()


def sign_message(message_hash: bytes, private_key_hex: str) -> bytes:
    """Sign message hash using Ed25519 private key. Returns 64-byte signature."""
    private_key_bytes = bytes.fromhex(private_key_hex)
    signing_key = SigningKey(private_key_bytes)
    signed = signing_key.sign(message_hash)
    return signed.signature


def run_once(db_path: str = "data.db") -> List[Dict[str, any]]:
    """Main oracle function: reads inventory, computes actions, signs and submits requests."""
    oracle_priv_hex = os.getenv("ORACLE_ED25519_PRIV_HEX")
    deployer_mnemonic = os.getenv("DEPLOYER_MNEMONIC")
    app_id = os.getenv("APP_ID")
    algod_address = os.getenv("ALGOD_ADDRESS", "https://testnet-api.algonode.cloud")

    if not oracle_priv_hex:
        raise ValueError("ORACLE_ED25519_PRIV_HEX not set in environment")
    if not deployer_mnemonic:
        raise ValueError("DEPLOYER_MNEMONIC not set in environment")
    if not app_id:
        raise ValueError("APP_ID not set in environment")

    app_id_int = int(app_id)

    db_file = Path(__file__).parent.parent / db_path
    if not db_file.exists():
        raise FileNotFoundError(f"Database not found: {db_file}")

    conn = sqlite3.connect(str(db_file))
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    c.execute("""
        SELECT kiosk_code, sku, quantity, over_supply_limit, under_supply_limit,
               acquired_price, suggested_selling_price, miscellaneous_cost
        FROM inventory
    """)
    rows = c.fetchall()
    conn.close()

    actions = []
    for row in rows:
        inv = row_to_inventory(dict(row))
        qty = inv["quantity"]
        min_limit = inv["min_limit"]
        max_limit = inv["max_limit"]
        acquired_price = inv.get("acquired_price", 0)
        suggested_selling_price = inv.get("suggested_selling_price", 0)
        miscellaneous_cost = inv.get("miscellaneous_cost", 0)

        if qty > max_limit:
            # Oversupply case: check financial feasibility before redistributing
            redistributable_qty = qty - max_limit
            expected_revenue = redistributable_qty * suggested_selling_price
            original_cost = redistributable_qty * acquired_price
            total_cost = original_cost + miscellaneous_cost
            net_profit = expected_revenue - total_cost

            # Only redistribute if financially viable (profitable or break-even, avoiding losses)
            # Consider it viable if net_profit >= 0 (break-even or profitable)
            if net_profit >= 0:
                action = {
                    "sku": inv["sku"],
                    "store_id": inv["store_id"],
                    "qty": redistributable_qty,
                    "action_type": "redistribute_out",
                    "net_profit": net_profit,
                    "expected_revenue": expected_revenue,
                    "total_cost": total_cost,
                }
                actions.append(action)
                print(
                    f"✓ {inv['sku']} @ {inv['store_id']}: Oversupply {redistributable_qty} units - "
                    f"Net profit: {net_profit:.2f} (Revenue: {expected_revenue:.2f}, Cost: {total_cost:.2f})"
                )
            else:
                print(
                    f"✗ {inv['sku']} @ {inv['store_id']}: Oversupply {redistributable_qty} units - "
                    f"SKIPPED (Net loss: {net_profit:.2f}, Cost: {total_cost:.2f} > Revenue: {expected_revenue:.2f})"
                )
        elif qty < min_limit:
            # Undersupply case: always create request (assuming receiving is always beneficial)
            # Note: For requests coming in, we typically don't have cost issues
            action = {
                "sku": inv["sku"],
                "store_id": inv["store_id"],
                "qty": min_limit - qty,
                "action_type": "request_in",
            }
            actions.append(action)

    if not actions:
        print("No actions needed - all inventory within limits")
        return []

    client = get_algod_client(algod_address)
    deployer_sk = mnemonic.to_private_key(deployer_mnemonic)
    deployer_addr = account.address_from_private_key(deployer_sk)

    submitted_txs = []
    current_nonce = int(time.time())

    for idx, action in enumerate(actions):
        try:
            nonce = current_nonce + idx
            message_hash = build_canonical_message(
                action["sku"], action["store_id"], action["qty"], nonce
            )

            signature = sign_message(message_hash, oracle_priv_hex)

            app = SupplyApp()
            app_client = ApplicationClient(
                client=client, app=app, signer=deployer_sk, app_id=app_id_int
            )

            result = app_client.call(
                SupplyApp.push_request,
                sku=action["sku"],
                store_id=action["store_id"],
                qty=action["qty"],
                nonce=nonce,
                signature=signature,
            )

            txid = result.tx_id
            print(f"Submitted tx {txid} for {action['sku']} at {action['store_id']}")

            wait_for_confirmation_with_retry(client, txid, timeout_rounds=10)
            print(f"Confirmed tx {txid}")

            submitted_txs.append(
                {
                    "sku": action["sku"],
                    "store_id": action["store_id"],
                    "amount": action["qty"],
                    "txid": txid,
                    "action_type": action["action_type"],
                }
            )

        except Exception as e:
            print(f"Error processing action {action}: {e}")
            continue

    print(f"Submitted {len(submitted_txs)} transactions successfully")
    return submitted_txs


if __name__ == "__main__":
    try:
        results = run_once()
        print(f"\nOracle run complete: {len(results)} requests submitted")
        for result in results:
            print(
                f"  - {result['sku']} @ {result['store_id']}: {result['amount']} (tx: {result['txid']})"
            )
    except Exception as e:
        print(f"Oracle execution failed: {e}")
        raise
