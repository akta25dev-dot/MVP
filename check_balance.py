"""Quick script to check deployer account balance."""

import os
from pathlib import Path
from dotenv import load_dotenv
from algosdk import mnemonic, account
from algosdk.v2client import algod

load_dotenv(Path(__file__).parent / ".env.local")

mn = os.getenv("DEPLOYER_MNEMONIC")
if not mn:
    print("ERROR: DEPLOYER_MNEMONIC not set in .env.local")
    exit(1)

pk = mnemonic.to_private_key(mn)
addr = account.address_from_private_key(pk)
client = algod.AlgodClient(
    "", os.getenv("ALGOD_ADDRESS", "https://testnet-api.algonode.cloud")
)

try:
    info = client.account_info(addr)
    balance = info["amount"] / 1_000_000
    print(f"Deployer Address: {addr}")
    print(f"Balance: {balance} ALGO")
    if balance < 0.1:
        print("\nWARNING: Low balance! You need at least 0.1 ALGO to deploy.")
        print("Get TestNet ALGO from: https://bank.testnet.algorand.network/")
        print(f"\nYour address to fund: {addr}")
    else:
        print("\n[OK] Sufficient balance for deployment")
except Exception as e:
    print(f"Error: {e}")
