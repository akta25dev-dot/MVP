# Supply Redistribution System - Algorand Blockchain Integration

Complete MVP for a supply redistribution system using Algorand TestNet, PyTEAL/Beaker smart contracts, Python oracle middleware, FastAPI backend, and React frontend.

## Project Overview

This system allows automated monitoring of inventory levels across multiple stores, detecting oversupply and undersupply conditions, and creating blockchain-backed redistribution requests with oracle-signed verification.

## Architecture

- **Smart Contract** (`contracts/supply_app.py`): Beaker application on Algorand storing requests in app boxes with Ed25519 signature verification
- **Oracle Middleware** (`middleware/oracle.py`): Reads inventory, computes redistribution actions, signs and submits blockchain transactions
- **FastAPI Backend** (`backend/api.py`): REST API to read blockchain requests and approve them
- **React Frontend** (`frontend/`): UI for viewing requests and approving via backend or Pera wallet
- **SQLite Database**: Local database matching akta-mmi schema for development

## Prerequisites

- Python 3.10+
- Node.js 18+ and npm
- Algorand TestNet account with ALGO (get free ALGO: https://bank.testnet.algorand.network/)
- Ed25519 keypair for oracle signing

## Setup Instructions

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Initialize Database

```bash
python db/init_db.py
```

This creates `data.db` with test inventory data across 3 stores (KIOSK001, KIOSK002, KIOSK003) including oversupply and undersupply cases.

### 3. Generate Oracle Keys

Generate Ed25519 keypair for oracle signing:

```bash
python scripts/generate_oracle_keys.py
```

### 4. Configure Environment

Create `.env.local` file in project root:

```bash
# Algorand Configuration
DEPLOYER_MNEMONIC=your 25-word mnemonic phrase here
ALGOD_ADDRESS=https://testnet-api.algonode.cloud

# Oracle Keys (from step 3)
ORACLE_ED25519_PRIV_HEX=your_private_key_hex_64_chars
ORACLE_ED25519_PUB_HEX=your_public_key_hex_64_chars

# Application ID (set after deployment)
APP_ID=
```

### 5. Deploy Smart Contract

```bash
python deploy.py
```

This will:

- Connect to TestNet
- Compile and deploy the Beaker application
- Write `APP_ID` to `.env.local`
- Validate account balance

**Note**: Ensure your deployer account has sufficient ALGO (at least 1 ALGO recommended).

### 6. Set Oracle Public Key

```bash
python admin/set_oracle.py
```

This calls the `set_oracle` method on the deployed contract to register the oracle public key.

### 7. Run Oracle Middleware

Execute the oracle to read inventory and submit requests:

```bash
python middleware/oracle.py
```

This will:

- Read inventory from `data.db`
- Identify oversupply (qty > max_limit) and undersupply (qty < min_limit) cases
- Build canonical messages and sign with oracle key
- Submit ApplicationNoOp transactions to `push_request` method
- Print submitted transaction IDs

### 8. Start FastAPI Backend

```bash
uvicorn backend.api:app --reload
```

Backend runs on `http://localhost:8000` with endpoints:

- `GET /requests` - List all redistribution requests
- `POST /approve` - Approve a request (requires `req_id` in body)

### 9. Start Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on `http://localhost:3000` (or configured port). The proxy is configured to forward API calls to the backend.

## Testing

Run end-to-end tests:

```bash
pytest tests/test_end_to_end.py -v
```

Tests will skip if required environment variables are not set or if blockchain network is unavailable.

## Integration with akta-mmi

### Frontend Integration

Components are designed to be integrated into akta-mmi:

1. Copy `frontend/src/components/RequestsList.tsx` and `ApproveWithPera.tsx` into `akta-mmi/src/components/`
2. Add route in `akta-mmi/src/App.tsx`:
   ```tsx
   <Route path="/supply-requests" element={<RequestsList />} />
   ```
3. Update API URL in components to point to deployed backend or `http://localhost:8000` in development

### Backend Integration

The FastAPI backend can be called from akta-mmi frontend:

- CORS is configured for `localhost:8080` (akta-mmi dev port)
- Use environment variable `VITE_API_URL` to point to backend
- When approving from akta-mmi, use the `/approve` endpoint with backend authentication

## Security Notes

⚠️ **Important**: Never commit secrets to version control.

- Keep `.env.local` in `.gitignore`
- Use environment variables or secure vaults in production
- Oracle private key should be stored securely (consider KMS or hardware security modules)
- Deployer mnemonic should never be shared or committed

## Project Structure

```
algokit-lora-mvp/
├── contracts/          # Beaker smart contracts
│   └── supply_app.py
├── db/                # Database initialization
│   └── init_db.py
├── middleware/         # Oracle middleware
│   ├── oracle.py
│   └── mapper.py
├── backend/            # FastAPI backend
│   └── api.py
├── admin/             # Admin CLI tools
│   ├── approve_helper.py
│   └── set_oracle.py
├── frontend/           # React frontend
│   ├── src/
│   │   └── components/
│   └── package.json
├── tests/              # Test suite
│   └── test_end_to_end.py
├── deploy.py           # Deployment script
├── requirements.txt     # Python dependencies
└── README.md
```

## Troubleshooting

### "Oracle not set" error

- Ensure `admin/set_oracle.py` was run successfully after deployment
- Verify `ORACLE_ED25519_PUB_HEX` in `.env.local` matches the keypair used for signing

### Transaction failures

- Check TestNet ALGO balance (minimum 0.1 ALGO recommended)
- Verify network connectivity to `ALGOD_ADDRESS`
- Check transaction IDs on AlgoExplorer: https://testnet.algoexplorer.io

### Database not found

- Run `python db/init_db.py` to create and seed database
- Ensure `data.db` is in project root

### Frontend proxy issues

- Verify backend is running on port 8000
- Check `frontend/vite.config.ts` proxy configuration
- Use direct API URL: `VITE_API_URL=http://localhost:8000`

## Next Steps

- [ ] Add Supabase integration option (read from akta-mmi database)
- [ ] Implement request matching (oversupply → undersupply)
- [ ] Add transaction history tracking
- [ ] Enhanced error handling and monitoring
- [ ] Production deployment configurations
- [ ] Integration tests with TestNet simulation

## License

MIT
