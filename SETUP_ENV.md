# Setting Up .env.local File

## ✅ .env.local Created!

The `.env.local` file has been created from `.env.example`. This file is intentionally **not** in git (it's in `.gitignore`) because it contains secrets.

## Next Steps: Fill in Your Values

Open `.env.local` and add your configuration:

### 1. Get Deployer Mnemonic

You need an Algorand TestNet account. **Option A: Generate a new one:**

```powershell
python -c "from algosdk import account, mnemonic; sk, addr = account.generate_account(); print('Address:', addr); print('Mnemonic:', mnemonic.from_private_key(sk))"
```

**Option B: Use existing account**

- If you already have a TestNet account, use your 25-word mnemonic

Add to `.env.local`:

```
DEPLOYER_MNEMONIC=your 25 word mnemonic phrase here
```

### 2. Generate Oracle Keys

Run:

```powershell
python scripts/generate_oracle_keys.py
```

This will output:

- `ORACLE_ED25519_PRIV_HEX=...`
- `ORACLE_ED25519_PUB_HEX=...`

Copy both lines to your `.env.local` file.

### 3. Fund Your Account

1. Check your balance: `python check_balance.py`
2. Copy your deployer address from the output
3. Go to: https://bank.testnet.algorand.network/
4. Request TestNet ALGO (minimum 0.1 ALGO needed)
5. Wait 1-2 minutes, then verify: `python check_balance.py`

### 4. Deploy Contract

Once you have a funded account and oracle keys in `.env.local`:

```powershell
python deploy.py
```

This will:

- Deploy the contract
- Automatically add `APP_ID=...` to `.env.local`

### 5. Set Oracle on Contract

```powershell
python admin/set_oracle.py
```

## Your .env.local Should Look Like This:

```
DEPLOYER_MNEMONIC=word1 word2 word3 ... word25
ALGOD_ADDRESS=https://testnet-api.algonode.cloud
ORACLE_ED25519_PRIV_HEX=64_hex_characters
ORACLE_ED25519_PUB_HEX=64_hex_characters
APP_ID=12345678
```

(APP_ID will be empty until you run `deploy.py`)

## Important Notes:

- ⚠️ **Never commit `.env.local` to git** - it contains secrets!
- ✅ The file is already in `.gitignore`
- ✅ Use `.env.example` as a template (it has no secrets)
- ✅ Each developer should create their own `.env.local`

