"""
FastAPI backend for supply redistribution system.
Provides endpoints to read blockchain requests and approve them.
"""

import os
from typing import List, Dict, Any, Optional
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from algosdk.v2client import algod
from algosdk import encoding
from dotenv import load_dotenv

from admin.approve_helper import approve_request_on_chain

load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env.local")

app = FastAPI(title="Supply Redistribution API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8080",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def validate_env() -> Dict[str, str]:
    """Validate required environment variables on startup."""
    required_vars = {
        "APP_ID": os.getenv("APP_ID"),
        "ALGOD_ADDRESS": os.getenv(
            "ALGOD_ADDRESS", "https://testnet-api.algonode.cloud"
        ),
    }

    missing = [k for k, v in required_vars.items() if not v and k != "ALGOD_ADDRESS"]
    if missing:
        raise ValueError(
            f"Missing required environment variables: {', '.join(missing)}"
        )

    return {
        "app_id": required_vars["APP_ID"],
        "algod_address": required_vars["ALGOD_ADDRESS"],
    }


env_config = None


def get_env_config():
    """Lazy load environment configuration."""
    global env_config
    if env_config is None:
        env_config = validate_env()
    return env_config


def get_algod_client() -> algod.AlgodClient:
    """Get AlgodClient instance."""
    config = get_env_config()
    return algod.AlgodClient(
        "", config["algod_address"], headers={"User-Agent": "algokit-lora-api"}
    )


def parse_box_value(box_value: bytes) -> Optional[Dict[str, Any]]:
    """Parse box value bytes to extract request fields."""
    try:
        pipes = []
        for i, byte in enumerate(box_value):
            if byte == ord("|"):
                pipes.append(i)

        if len(pipes) < 4:
            return None

        sku = box_value[: pipes[0]].decode("utf-8")
        store_id = box_value[pipes[0] + 1 : pipes[1]].decode("utf-8")
        qty_bytes = box_value[pipes[1] + 1 : pipes[2]]
        nonce_bytes = box_value[pipes[2] + 1 : pipes[3]]
        status_bytes = box_value[pipes[3] + 1 :]

        qty = (
            int.from_bytes(qty_bytes[:8], byteorder="big", signed=False)
            if len(qty_bytes) >= 8
            else 0
        )
        nonce = (
            int.from_bytes(nonce_bytes[:8], byteorder="big", signed=False)
            if len(nonce_bytes) >= 8
            else 0
        )
        status = status_bytes.decode("utf-8")

        if "approved" in status:
            status = "approved"
        elif status.startswith("pending"):
            status = "pending"

        return {
            "sku": sku,
            "store_id": store_id,
            "qty": qty,
            "nonce": nonce,
            "status": status,
        }
    except Exception as e:
        print(f"Error parsing box value: {e}, raw: {box_value.hex()}")
        return None


@app.on_event("startup")
async def startup_event():
    """Validate configuration on startup."""
    print(f"Starting Supply Redistribution API")
    try:
        config = get_env_config()
        print(f"  App ID: {config['app_id']}")
        print(f"  Algod: {config['algod_address']}")
    except ValueError as e:
        print(f"  ⚠️  Warning: {e}")
        print("  Server started but endpoints requiring APP_ID will fail")


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "Supply Redistribution API"}


@app.get("/requests")
async def get_requests() -> List[Dict[str, Any]]:
    """Get all redistribution requests from blockchain app boxes."""
    try:
        config = get_env_config()
    except ValueError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Configuration error: {str(e)}. Deploy contract and set APP_ID.",
        )

    client = get_algod_client()
    app_id = int(config["app_id"])

    try:
        requests = []
        max_requests = 100

        for req_id in range(max_requests):
            box_key = f"req_{req_id}".encode("utf-8")
            try:
                box_key_b64 = encoding.base64.b64encode(box_key)
                box_info = client.application_box_by_name(app_id, box_key_b64)
                if box_info and "value" in box_info:
                    box_value_b64 = box_info["value"]
                    box_value_bytes = encoding.base64.b64decode(box_value_b64)
                    parsed = parse_box_value(box_value_bytes)
                    if parsed:
                        parsed["req_id"] = req_id
                        requests.append(parsed)
            except Exception:
                continue

        return requests

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to fetch requests: {str(e)}"
        )


class ApproveRequest(BaseModel):
    """Request model for approval endpoint."""

    req_id: int


@app.post("/approve")
async def approve_request(req: ApproveRequest) -> Dict[str, str]:
    """Approve a redistribution request on-chain."""
    try:
        txid = approve_request_on_chain(req.req_id)
        return {"txid": txid, "status": "approved"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to approve request: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
