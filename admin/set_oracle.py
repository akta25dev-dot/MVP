"""
CLI script to set the oracle public key on the smart contract.
Must be called after deploying the contract and generating oracle keys.
"""

import os
import sys
from pathlib import Path
from algosdk import mnemonic, account
from algosdk.v2client import algod
from algosdk.transaction import ApplicationCallTxn, wait_for_confirmation
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env.local")


def get_algod_client(address: str) -> algod.AlgodClient:
    """Create and return AlgodClient instance."""
    return algod.AlgodClient(
        "", address, headers={"User-Agent": "algokit-lora-set-oracle"}
    )


def wait_for_confirmation_safe(
    client: algod.AlgodClient, txid: str, timeout_rounds: int = 10
):
    """Wait for transaction confirmation."""
    import time

    start_round = client.status().get("last-round")
    current_round = start_round

    while current_round < start_round + timeout_rounds:
        try:
            txinfo = client.pending_transaction_info(txid)
            if txinfo.get("confirmed-round", 0) > 0:
                return txinfo
        except Exception:
            time.sleep(1)
            current_round = client.status().get("last-round")

    raise Exception(f"Transaction {txid} not confirmed after {timeout_rounds} rounds")


def main():
    """Main CLI entry point."""
    oracle_pub_hex = os.getenv("ORACLE_ED25519_PUB_HEX")
    deployer_mnemonic = os.getenv("DEPLOYER_MNEMONIC")
    app_id = os.getenv("APP_ID")
    algod_address = os.getenv("ALGOD_ADDRESS", "https://testnet-api.algonode.cloud")

    if not oracle_pub_hex:
        print("ERROR: ORACLE_ED25519_PUB_HEX not set in .env.local")
        sys.exit(1)
    if not deployer_mnemonic:
        print("ERROR: DEPLOYER_MNEMONIC not set in .env.local")
        sys.exit(1)
    if not app_id:
        print("ERROR: APP_ID not set in .env.local")
        sys.exit(1)

    try:
        oracle_pub_bytes = bytes.fromhex(oracle_pub_hex)
        if len(oracle_pub_bytes) != 32:
            raise ValueError(
                f"Oracle public key must be 32 bytes (64 hex chars), got {len(oracle_pub_bytes)} bytes"
            )
    except Exception as e:
        print(f"ERROR: Invalid ORACLE_ED25519_PUB_HEX: {e}")
        sys.exit(1)

    app_id_int = int(app_id)

    print(f"Connecting to {algod_address}...")
    client = get_algod_client(algod_address)
    deployer_sk = mnemonic.to_private_key(deployer_mnemonic)
    deployer_addr = account.address_from_private_key(deployer_sk)

    account_info = client.account_info(deployer_addr)
    balance_microalgos = account_info.get("amount", 0)
    balance_algos = balance_microalgos / 1_000_000
    print(f"Deployer address: {deployer_addr}")
    print(f"Balance: {balance_algos} ALGO")

    if balance_algos < 0.1:
        print("WARNING: Low balance, transaction may fail")

    suggested_params = client.suggested_params()

    print(f"Setting oracle public key on app {app_id_int}...")
    txn = ApplicationCallTxn(
        sender=deployer_addr,
        sp=suggested_params,
        index=app_id_int,
        on_complete=None,
        app_args=[oracle_pub_bytes],
    )

    signed_txn = txn.sign(deployer_sk)
    txid = client.send_transaction(signed_txn)
    print(f"Transaction submitted: {txid}")

    print("Waiting for confirmation...")
    try:
        wait_for_confirmation_safe(client, txid, timeout_rounds=10)
        print(f"✓ Oracle public key set successfully!")
        print(f"  Transaction ID: {txid}")
        print(f"  Oracle pubkey: {oracle_pub_hex}")
    except Exception as e:
        print(f"ERROR: Failed to confirm transaction: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
