# Next Steps - Oracle Keys Done ✅

## Current Status
- ✅ Oracle keys set in `.env.local`
- ⏳ Deployer account needs to be configured
- ⏳ Contract needs deployment

## Step-by-Step Next Actions

### 1. Set Deployer Mnemonic (if not done)

You need a TestNet account mnemonic. If you don't have one:

**Option A: Generate new account**
```python
python -c "from algosdk import account, mnemonic; sk, addr = account.generate_account(); print('Address:', addr); print('Mnemonic:', mnemonic.from_private_key(sk))"
```

**Option B: Use existing TestNet account**
- Copy your 25-word mnemonic phrase

Add to `.env.local`:
```
DEPLOYER_MNEMONIC=your 25 word mnemonic phrase here
```

### 2. Fund Your Deployer Account

1. Run: `python check_balance.py`
2. Copy your deployer address from output
3. Go to: https://bank.testnet.algorand.network/
4. Paste address and request ALGO (minimum 0.1 ALGO needed)
5. Wait 1-2 minutes, then re-run: `python check_balance.py` to confirm

### 3. Deploy Smart Contract

Once funded (balance > 0.1 ALGO):
```powershell
python deploy.py
```

This will:
- Connect to TestNet
- Build the application
- Deploy and get APP_ID
- Write APP_ID to `.env.local`

**Expected output:**
```
✓ Application deployed!
  App ID: 12345678
  ...
✓ APP_ID written to .env.local
```

### 4. Set Oracle on Contract

After deployment:
```powershell
python admin/set_oracle.py
```

**Expected output:**
```
✓ Oracle public key set successfully!
  Transaction ID: ABC123...
```

### 5. Run Oracle Middleware

Submit requests to blockchain:
```powershell
python middleware/oracle.py
```

**Expected output:**
```
Submitted tx ABC123... for SKU001 at KIOSK001
Confirmed tx ABC123...
Submitted 7 transactions successfully
```

### 6. Test Backend

Backend should already be running. If not:
```powershell
uvicorn backend.api:app --reload
```

Test endpoint:
```powershell
curl http://localhost:8000/requests
```

Should return JSON array of requests.

### 7. Test Frontend (optional)

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:3000

---

## Quick Command Sequence

```powershell
# 1. Check if everything is ready
python check_balance.py

# 2. If balance OK, deploy
python deploy.py

# 3. Set oracle
python admin/set_oracle.py

# 4. Run oracle (create requests)
python middleware/oracle.py

# 5. Test (backend should be running)
curl http://localhost:8000/requests
```

## If You Hit Errors

**"Low balance"**: Get ALGO from https://bank.testnet.algorand.network/

**"DEPLOYER_MNEMONIC not set"**: Add it to `.env.local`

**"ModuleNotFoundError"**: Run `pip install -r requirements.txt` (dependencies)

**"APP_ID not set"**: Normal before deployment. Deploy first, then it gets set automatically.

---

## Current Checklist

- [x] Oracle keys set
- [ ] Deployer mnemonic set in `.env.local`
- [ ] Deployer account funded (>0.1 ALGO)
- [ ] Contract deployed
- [ ] Oracle set on contract
- [ ] Oracle middleware run (creates requests)
- [ ] Backend serving requests
- [ ] Frontend running (optional)

Start with `python check_balance.py` to see current status!


