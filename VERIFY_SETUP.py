"""
Quick verification script to check if setup is correct.
Run after installing dependencies and configuring .env.local
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment
env_file = Path(__file__).parent / ".env.local"
if env_file.exists():
    load_dotenv(dotenv_path=env_file)
else:
    print("⚠️  .env.local not found. Create it from .env.example")
    sys.exit(1)

print("=" * 60)
print("Setup Verification")
print("=" * 60)

# Check Python libraries
print("\n1. Checking Python libraries...")
try:
    import beaker
    import pyteal
    import algosdk
    import nacl
    import fastapi

    print("   [OK] All required libraries installed")
except ImportError as e:
    print(f"   ✗ Missing library: {e}")
    print("   Run: pip install -r requirements.txt")
    sys.exit(1)

# Check database
print("\n2. Checking database...")
db_path = Path(__file__).parent / "data.db"
if db_path.exists():
    import sqlite3

    conn = sqlite3.connect(str(db_path))
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM inventory")
    count = c.fetchone()[0]
    conn.close()
    if count > 0:
        print(f"   [OK] Database exists with {count} records")
    else:
        print("   ⚠️  Database exists but empty. Run: python db/init_db.py")
else:
    print("   ⚠️  Database not found. Run: python db/init_db.py")

# Check environment variables
print("\n3. Checking environment variables...")
required = {
    "DEPLOYER_MNEMONIC": os.getenv("DEPLOYER_MNEMONIC"),
    "ORACLE_ED25519_PRIV_HEX": os.getenv("ORACLE_ED25519_PRIV_HEX"),
    "ORACLE_ED25519_PUB_HEX": os.getenv("ORACLE_ED25519_PUB_HEX"),
    "APP_ID": os.getenv("APP_ID"),
    "ALGOD_ADDRESS": os.getenv("ALGOD_ADDRESS", "https://testnet-api.algonode.cloud"),
}

all_ok = True
for key, value in required.items():
    if key == "APP_ID" and not value:
        print(f"   ⚠️  {key}: Not set (expected before deployment)")
    elif not value:
        print(f"   ✗ {key}: Not set")
        all_ok = False
    else:
        # Mask sensitive values
        if "MNEMONIC" in key or "PRIV" in key:
            display = value[:10] + "..." if len(value) > 10 else "***"
        else:
            display = value
        print(f"   [OK] {key}: {display}")

if not all_ok:
    print("\n   Fill missing values in .env.local")

# Check deployer account balance
print("\n4. Checking deployer account...")
deployer_mnemonic = os.getenv("DEPLOYER_MNEMONIC")
if deployer_mnemonic:
    try:
        from algosdk import mnemonic, account
        from algosdk.v2client import algod

        deployer_sk = mnemonic.to_private_key(deployer_mnemonic)
        deployer_addr = account.address_from_private_key(deployer_sk)
        algod_addr = required["ALGOD_ADDRESS"]
        client = algod.AlgodClient("", algod_addr)
        account_info = client.account_info(deployer_addr)
        balance = account_info.get("amount", 0) / 1_000_000

        print(f"   [OK] Address: {deployer_addr}")
        print(f"   [OK] Balance: {balance} ALGO")
        if balance < 0.1:
            print("   ⚠️  Low balance! Get TestNet ALGO from:")
            print("      https://bank.testnet.algorand.network/")
    except Exception as e:
        print(f"   ✗ Error checking account: {e}")

# Check oracle key format
print("\n5. Checking oracle keys...")
priv_hex = os.getenv("ORACLE_ED25519_PRIV_HEX")
pub_hex = os.getenv("ORACLE_ED25519_PUB_HEX")
if priv_hex and pub_hex:
    try:
        priv_bytes = bytes.fromhex(priv_hex)
        pub_bytes = bytes.fromhex(pub_hex)
        if len(priv_bytes) == 32 and len(pub_bytes) == 32:
            print("   [OK] Oracle keys have correct format (32 bytes each)")
        else:
            print(
                f"   ✗ Oracle keys have wrong length: priv={len(priv_bytes)}, pub={len(pub_bytes)}"
            )
    except Exception as e:
        print(f"   ✗ Invalid oracle key format: {e}")

# Check if contract is deployed
print("\n6. Checking contract deployment...")
app_id = os.getenv("APP_ID")
if app_id:
    try:
        from algosdk.v2client import algod

        algod_addr = required["ALGOD_ADDRESS"]
        client = algod.AlgodClient("", algod_addr)
        app_info = client.application_info(int(app_id))
        print(f"   [OK] Contract deployed (App ID: {app_id})")

        # Check if oracle is set
        global_state = app_info.get("params", {}).get("global-state", [])
        oracle_set = False
        for state in global_state:
            key = state.get("key", "")
            if "oracle" in key.lower():
                oracle_set = True
                break

        if oracle_set:
            print("   [OK] Oracle public key is set on contract")
        else:
            print("   ⚠️  Oracle not set. Run: python admin/set_oracle.py")
    except Exception as e:
        print(f"   ✗ Error checking contract: {e}")
        print(f"      App ID: {app_id}")
else:
    print("   ⚠️  APP_ID not set. Deploy contract: python deploy.py")

print("\n" + "=" * 60)
print("Verification complete!")
print("=" * 60)

if all_ok and app_id:
    print("\n[SUCCESS] Setup looks good! Next steps:")
    print("   1. python middleware/oracle.py  (to submit requests)")
    print("   2. uvicorn backend.api:app --reload  (start API)")
    print("   3. cd frontend && npm install && npm run dev  (start UI)")
else:
    print("\n⚠️  Some setup incomplete. Fix issues above and re-run this script.")
