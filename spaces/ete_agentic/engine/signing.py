"""Evidence and signature layer · 密码学审计脊柱.

Canonical hashing + detached signatures over every computed record, so any
third party can re-run the computation and verify the signature chain.

Ships with Ed25519 (widely deployable today). The backend is pluggable so a
post-quantum scheme (ML-DSA / Dilithium via liboqs) can be swapped in with
no change to callers, and high-frequency checks can be pushed down into an
HSM / FPGA signing path in the trusted-gateway deployment tier.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from typing import Any, Protocol

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)


def canonical_json(obj: Any) -> bytes:
    """Stable serialization: sorted keys, no whitespace drift."""
    if is_dataclass(obj) and not isinstance(obj, type):
        obj = asdict(obj)
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode()


def digest_of(obj: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(obj)).hexdigest()


class Signer(Protocol):
    """Pluggable signature backend (software Ed25519, PQC, HSM/FPGA)."""

    scheme: str

    def sign(self, payload: bytes) -> bytes: ...
    def public_key_hex(self) -> str: ...


class Ed25519Signer:
    scheme = "ed25519"

    def __init__(self, private_key: Ed25519PrivateKey | None = None):
        self._key = private_key or Ed25519PrivateKey.generate()

    def sign(self, payload: bytes) -> bytes:
        return self._key.sign(payload)

    def public_key_hex(self) -> str:
        pub: Ed25519PublicKey = self._key.public_key()
        from cryptography.hazmat.primitives.serialization import (
            Encoding,
            PublicFormat,
        )

        return pub.public_bytes(Encoding.Raw, PublicFormat.Raw).hex()


def signed_record(
    claim_generator: str,
    assertion_label: str,
    payload: Any,
    signer: Signer,
    sources: list[str],
) -> dict[str, Any]:
    """Emit one C2PA-shaped evidence record.

    Guardrail 01 is enforced structurally: `sources` is required, so no
    record exists without its provenance.
    """
    if not sources:
        raise ValueError("Guardrail 01 (证据强制): a record requires at least one source.")
    body = {
        "claim_generator": claim_generator,
        "assertion": assertion_label,
        "payload": payload if not is_dataclass(payload) else asdict(payload),
        "sources": sources,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }
    payload_bytes = canonical_json(body)
    return {
        **body,
        "digest": "sha256:" + hashlib.sha256(payload_bytes).hexdigest(),
        "signature": {
            "scheme": signer.scheme,
            "public_key": signer.public_key_hex(),
            "value": signer.sign(payload_bytes).hex(),
        },
    }
