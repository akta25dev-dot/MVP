"""
Helper functions for approving redistribution requests on-chain.
Used by FastAPI backend and admin CLI tools.
"""

import os
from typing import Dict
from pathlib import Path
from algosdk import mnemonic, account
from algosdk.v2client import algod
from algosdk.transaction import ApplicationCallTxn, wait_for_confirmation
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env.local")


def get_algod_client(address: str) -> algod.AlgodClient:
    """Create and return AlgodClient instance."""
    return algod.AlgodClient(
        "", address, headers={"User-Agent": "algokit-lora-approver"}
    )


def wait_for_confirmation(
    client: algod.AlgodClient, txid: str, timeout_rounds: int = 10
) -> Dict:
    """Wait for transaction confirmation."""
    import time

    start_round = client.status().get("last-round")
    current_round = start_round

    while current_round < start_round + timeout_rounds:
        try:
            txinfo = client.pending_transaction_info(txid)
            if txinfo.get("confirmed-round", 0) > 0:
                return txinfo
            if txinfo.get("pool-error"):
                raise Exception(f"Transaction pool error: {txinfo['pool-error']}")
        except Exception as e:
            if "not found" in str(e).lower():
                time.sleep(1)
                current_round = client.status().get("last-round")
                continue
            raise

    raise Exception(f"Transaction {txid} not confirmed after {timeout_rounds} rounds")


def approve_request_on_chain(req_id: int) -> str:
    """Approve a redistribution request on-chain."""
    deployer_mnemonic = os.getenv("DEPLOYER_MNEMONIC")
    app_id = os.getenv("APP_ID")
    algod_address = os.getenv("ALGOD_ADDRESS", "https://testnet-api.algonode.cloud")

    if not deployer_mnemonic:
        raise ValueError("DEPLOYER_MNEMONIC not set in environment")
    if not app_id:
        raise ValueError("APP_ID not set in environment")

    app_id_int = int(app_id)

    client = get_algod_client(algod_address)
    deployer_sk = mnemonic.to_private_key(deployer_mnemonic)
    deployer_addr = account.address_from_private_key(deployer_sk)

    suggested_params = client.suggested_params()

    txn = ApplicationCallTxn(
        sender=deployer_addr,
        sp=suggested_params,
        index=app_id_int,
        on_complete=None,
        app_args=[req_id.to_bytes(8, "big")],
    )

    signed_txn = txn.sign(deployer_sk)
    txid = client.send_transaction(signed_txn)

    wait_for_confirmation(client, txid, timeout_rounds=10)

    return txid
