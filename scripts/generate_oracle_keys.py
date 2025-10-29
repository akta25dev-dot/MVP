"""
Helper script to generate Ed25519 keypair for oracle signing.
Run this and add the output to .env.local
"""

from nacl.signing import SigningKey
from nacl.encoding import HexEncoder


def main():
    """Generate and print oracle keys."""
    sk = SigningKey.generate()
    priv_hex = sk.encode(encoder=HexEncoder()).decode()
    pub_hex = sk.verify_key.encode(encoder=HexEncoder()).decode()

    print("=" * 60)
    print("Oracle Ed25519 Keypair Generated")
    print("=" * 60)
    print("\nAdd these to your .env.local file:\n")
    print(f"ORACLE_ED25519_PRIV_HEX={priv_hex}")
    print(f"ORACLE_ED25519_PUB_HEX={pub_hex}")
    print("\n" + "=" * 60)
    print("⚠️  Keep the private key secure and never commit it to version control!")
    print("=" * 60)


if __name__ == "__main__":
    main()
