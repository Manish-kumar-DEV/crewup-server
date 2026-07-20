"""Ed25519 verification for signed report uploads.

Swift's `Curve25519.Signing` (CryptoKit) produces standard Ed25519 signatures
— verified interoperable with Python's `cryptography` library empirically
before this endpoint was built (raw-key + raw-message + raw-signature bytes
round-tripped cleanly). Verification here always runs against the *literal*
bytes the client sent (`canonical_report_json`, exactly what `ReportSigner`
fed into `key.signature(for:)` on-device) — never a server-side
re-serialization of parsed JSON, which would be fragile across Swift's and
Python's differing float/key-order formatting.
"""

import base64

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def verify_signature(public_key_b64: str, signature_b64: str, message: bytes) -> bool:
    try:
        public_key = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key_b64))
        signature = base64.b64decode(signature_b64)
    except Exception:
        return False
    try:
        public_key.verify(signature, message)
        return True
    except InvalidSignature:
        return False
