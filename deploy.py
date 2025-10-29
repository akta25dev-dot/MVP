"""
Deployment script for Supply Redistribution smart contract.
Compiles and deploys the Beaker application to Algorand TestNet.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from beaker import Application
from algosdk.v2client import algod
from algosdk import account, mnemonic
from algosdk.transaction import wait_for_confirmation

from contracts.supply_app import SupplyApp

load_dotenv(dotenv_path=Path(__file__).parent / ".env.local")


def get_algod_client(address: str) -> algod.AlgodClient:
    """Create and return AlgodClient instance."""
    return algod.AlgodClient("", address, headers={"User-Agent": "algokit-lora-deploy"})


def main():
    """Main deployment function."""
    deployer_mnemonic = os.getenv("DEPLOYER_MNEMONIC")
    algod_address = os.getenv("ALGOD_ADDRESS", "https://testnet-api.algonode.cloud")

    if not deployer_mnemonic:
        print("ERROR: DEPLOYER_MNEMONIC not set in .env.local")
        sys.exit(1)

    try:
        deployer_sk = mnemonic.to_private_key(deployer_mnemonic)
        deployer_addr = account.address_from_private_key(deployer_sk)
    except Exception as e:
        print(f"ERROR: Invalid mnemonic: {e}")
        sys.exit(1)

    print(f"Connecting to {algod_address}...")
    client = get_algod_client(algod_address)

    try:
        account_info = client.account_info(deployer_addr)
        balance_microalgos = account_info.get("amount", 0)
        balance_algos = balance_microalgos / 1_000_000
        print(f"Deployer address: {deployer_addr}")
        print(f"Balance: {balance_algos} ALGO")

        if balance_algos < 1.0:
            print("WARNING: Low balance. You may need TestNet ALGO.")
            print("  Get free ALGO: https://bank.testnet.algorand.network/")
            response = input("Continue anyway? (y/N): ")
            if response.lower() != "y":
                sys.exit(1)
    except Exception as e:
        print(f"ERROR: Failed to check account balance: {e}")
        sys.exit(1)

    print("\nBuilding application...")
    try:
        app = SupplyApp()
        app.build(client)
        print("✓ Application built successfully")
    except Exception as e:
        print(f"ERROR: Failed to build application: {e}")
        sys.exit(1)

    print("\nDeploying application to TestNet...")
    try:
        from beaker.client import ApplicationClient

        app_client = ApplicationClient(client=client, app=app, signer=deployer_sk)
        app_id, app_addr, txid = app_client.create()

        print(f"✓ Application deployed!")
        print(f"  App ID: {app_id}")
        print(f"  App Address: {app_addr}")
        print(f"  Transaction ID: {txid}")

        print("\nWaiting for confirmation...")
        wait_for_confirmation(client, txid, 10)
        print("✓ Transaction confirmed")

    except Exception as e:
        print(f"ERROR: Deployment failed: {e}")
        sys.exit(1)

    env_file = Path(__file__).parent / ".env.local"
    env_content = ""
    if env_file.exists():
        env_content = env_file.read_text()

    if "APP_ID=" in env_content:
        lines = env_content.split("\n")
        updated_lines = []
        for line in lines:
            if line.startswith("APP_ID="):
                updated_lines.append(f"APP_ID={app_id}")
            else:
                updated_lines.append(line)
        env_content = "\n".join(updated_lines)
    else:
        env_content += f"\nAPP_ID={app_id}\n"

    env_file.write_text(env_content)
    print(f"\n✓ APP_ID written to .env.local")

    print("\n" + "=" * 60)
    print("Deployment complete!")
    print("=" * 60)
    print(f"\nNext steps:")
    print("1. Generate oracle keys:")
    print("   python scripts/generate_oracle_keys.py")
    print("2. Add oracle keys to .env.local")
    print("3. Run: python admin/set_oracle.py")
    print("4. Initialize database: python db/init_db.py")
    print("5. Run oracle: python middleware/oracle.py")
    print("6. Start backend: uvicorn backend.api:app --reload")
    print()


if __name__ == "__main__":
    main()
