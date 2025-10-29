# Technical Notes: Canonical Message Format and Encoding

## Canonical Message Format

The canonical message for oracle signature verification follows this exact format:

```
sha256(sku + "|" + store_id + "|" + Itob(qty) + "|" + Itob(nonce))
```

Where:

- `sku`: UTF-8 encoded string (product SKU)
- `"|"`: Literal pipe separator (1 byte)
- `store_id`: UTF-8 encoded string (kiosk code)
- `qty`: 8-byte big-endian unsigned integer (uint64)
- `nonce`: 8-byte big-endian unsigned integer (uint64)

### Encoding Details

#### Itob (Integer to Bytes)

Both `qty` and `nonce` are encoded as 8-byte big-endian unsigned integers:

**Python:**

```python
qty_bytes = qty.to_bytes(8, byteorder="big", signed=False)
nonce_bytes = nonce.to_bytes(8, byteorder="big", signed=False)
```

**PyTEAL:**

```python
Itob(qty)  # Int to 8-byte big-endian bytes
Itob(nonce)
```

### Box Storage Format

Box keys: `"req_" + Itob(request_counter)`
Box values: `sku|store_id|qty|nonce|status` (UTF-8 with pipe separators)

## Security

- Ed25519 signature verification on-chain
- Nonce replay protection (monotonic counter)
- Creator-only approval method
