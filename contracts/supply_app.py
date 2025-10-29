"""
Supply Redistribution Smart Contract on Algorand
Uses Beaker framework for application state and methods.
"""

# pragma version 6
from pyteal import *
from beaker import Application, GlobalStateValue, Authorize


# Helper function to form box key: "req_<req_id>"
def box_key(req_id: Expr) -> Expr:
    """Forms box key as bytes: b'req_' + Itob(req_id)"""
    return Concat(Bytes("req_"), Itob(req_id))


class SupplyApp(Application):
    """Beaker Application for supply redistribution requests with oracle verification."""

    # Global state: Oracle public key (32 bytes Ed25519)
    oracle_pub: GlobalStateValue = GlobalStateValue(
        stack_type=TealType.bytes,
        default=Bytes(""),
        descr="Oracle Ed25519 public key (32 bytes)",
    )

    # Global state: Monotonic request counter
    request_counter: GlobalStateValue = GlobalStateValue(
        stack_type=TealType.uint64,
        default=Int(0),
        descr="Monotonic counter for request IDs",
    )

    # Global state: Last accepted nonce for replay protection
    last_nonce: GlobalStateValue = GlobalStateValue(
        stack_type=TealType.uint64,
        default=Int(0),
        descr="Last accepted nonce to prevent replay attacks",
    )

    @create
    def create(self):
        """Initialize application state on creation."""
        return Seq(
            self.oracle_pub.set(Bytes("")),
            self.request_counter.set(Int(0)),
            self.last_nonce.set(Int(0)),
            Approve(),
        )

    @external(authorize=Authorize.only_creator())
    def set_oracle(self, pubkey: abi.StaticBytes[Literal[32]]):
        """Set the oracle public key. Only callable by creator."""
        return self.oracle_pub.set(pubkey.get())

    @external
    def push_request(
        self,
        sku: abi.String,
        store_id: abi.String,
        qty: abi.Uint64,
        nonce: abi.Uint64,
        signature: abi.DynamicBytes,
    ):
        """
        Push a redistribution request with oracle signature verification.
        Canonical message format: sha256(sku + "|" + store_id + "|" + Itob(qty) + "|" + Itob(nonce))
        """
        # Verify oracle is set
        oracle_set = self.oracle_pub.get() != Bytes("")
        # Check nonce > last_nonce
        nonce_valid = nonce.get() > self.last_nonce.get()

        # Build canonical message bytes for verification
        separator = Bytes("|")
        message = Concat(
            sku.get(),
            separator,
            store_id.get(),
            separator,
            Itob(qty.get()),
            separator,
            Itob(nonce.get()),
        )

        # Hash the message
        message_hash = Sha256(message)

        # Verify Ed25519 signature
        sig_valid = Ed25519Verify(message_hash, signature.get(), self.oracle_pub.get())

        # Get current request counter and form box key
        current_counter = self.request_counter.get()
        key = box_key(current_counter)

        # Build box value: sku|store_id|qty_str|nonce_str|pending
        qty_str = Itob(qty.get())
        nonce_str = Itob(nonce.get())
        box_value = Concat(
            sku.get(),
            separator,
            store_id.get(),
            separator,
            qty_str,
            separator,
            nonce_str,
            separator,
            Bytes("pending"),
        )

        # Store request in box, update state
        return Seq(
            Assert(oracle_set, comment="Oracle not set"),
            Assert(nonce_valid, comment="Nonce must be greater than last_nonce"),
            Assert(sig_valid, comment="Invalid signature"),
            App.box_put(key, box_value),
            self.last_nonce.set(nonce.get()),
            self.request_counter.set(current_counter + Int(1)),
            Approve(),
        )

    @external(authorize=Authorize.only_creator())
    def approve_request(self, req_id: abi.Uint64):
        """Approve a redistribution request. Only callable by creator/admin."""
        key = box_key(req_id.get())

        # Read current box value
        box_exists = App.box_length(key)
        current_value = App.box_get(key)

        # Parse current value and append |approved
        separator = Bytes("|")
        approved_value = Concat(current_value.value(), separator, Bytes("approved"))

        # Emit log
        log_msg = Concat(
            Bytes("APPROVE:"),
            Itob(req_id.get()),
            Bytes(":"),
            current_value.value(),
        )

        return Seq(
            Assert(box_exists.value() > Int(0), comment="Request box not found"),
            App.box_put(key, approved_value),
            Log(log_msg),
            Approve(),
        )
