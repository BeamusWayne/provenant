"""Proof Receipts — the cryptographic artifact at the heart of Provenant.

A Proof Receipt is the evidence that a number was *computed*, not *claimed*. It
binds, under an HMAC signature:

    {schema version, formula id, the exact operands and where each came from,
     the output, the unit, when, and which key signed}  ->  signature

The signature lets anyone holding the key confirm three things at once:

* **Integrity** — none of the bound fields were altered after signing.
* **Provenance** — every operand carries a ``source_span_id`` tracing it back to a
  cell in the user's document (or to another receipt, for chained derivations).
* **Authenticity** — it was issued by *our* compute engine, not minted by an LLM.

The display layer (:mod:`provenant.core.display_contract`) refuses to render any
figure that is not backed by a receipt that verifies here. That refusal is the
product: the agent cannot bluff a number past the serialization boundary.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import sys
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from provenant.core.money import canonical_bytes

__all__ = [
    "InputOrigin",
    "ProofReceipt",
    "ReceiptBook",
    "ReceiptInput",
    "ReceiptSigner",
    "SigningKey",
    "SourceSpan",
]

RECEIPT_SCHEMA_VERSION = 1

InputOrigin = Literal["source", "constant", "derived"]


class SourceSpan(BaseModel):
    """Where a raw value physically came from in the user's document."""

    model_config = ConfigDict(frozen=True)

    span_id: str = Field(description="Stable id, e.g. 'line:14:unit_price'.")
    doc_id: str
    locator: str = Field(description="Human-readable location, e.g. 'p1, line 14, Unit Price'.")
    text: str = Field(description="The raw extracted text for this cell.")
    page: int | None = None
    bbox: tuple[float, float, float, float] | None = None
    confidence: float = 1.0


class ReceiptInput(BaseModel):
    """One operand bound into a receipt, with its provenance."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(description="Operand name as the formula expects it, e.g. 'qty'.")
    value: Decimal
    origin: InputOrigin = "source"
    source_span_id: str | None = Field(
        default=None, description="Provenance span for origin='source'."
    )
    derived_from_receipt_id: str | None = Field(
        default=None, description="Upstream receipt for origin='derived'."
    )


class ProofReceipt(BaseModel):
    """A signed statement that ``output`` is the deterministic result of applying
    ``formula_id`` to ``inputs``. Immutable once issued."""

    model_config = ConfigDict(frozen=True)

    receipt_id: str
    schema_version: int = RECEIPT_SCHEMA_VERSION
    formula_id: str
    formula_expr: str
    inputs: tuple[ReceiptInput, ...]
    output: Decimal
    unit: str = "USD"
    created_at: datetime
    key_id: str
    signature: str

    def signed_payload(self) -> dict[str, object]:
        """The exact logical object the signature covers (excludes id + signature)."""
        return {
            "v": self.schema_version,
            "formula_id": self.formula_id,
            "formula_expr": self.formula_expr,
            "inputs": [i.model_dump() for i in self.inputs],
            "output": self.output,
            "unit": self.unit,
            "created_at": self.created_at,
            "key_id": self.key_id,
        }


class SigningKey:
    """A symmetric HMAC key. The id is a public fingerprint; the bytes are secret."""

    __slots__ = ("_key", "key_id")

    def __init__(self, key: bytes, key_id: str | None = None) -> None:
        if len(key) < 32:
            raise ValueError("signing key must be at least 32 bytes")
        self._key = key
        self.key_id = key_id or self._fingerprint(key)

    @staticmethod
    def _fingerprint(key: bytes) -> str:
        return hashlib.sha256(b"provenant-keyid:" + key).hexdigest()[:8]

    @classmethod
    def generate(cls) -> SigningKey:
        return cls(os.urandom(32))

    @classmethod
    def from_hex(cls, hex_key: str) -> SigningKey:
        return cls(bytes.fromhex(hex_key.strip()))

    def hmac_hex(self, payload: bytes) -> str:
        return hmac.new(self._key, payload, hashlib.sha256).hexdigest()

    def verify(self, payload: bytes, signature: str) -> bool:
        return hmac.compare_digest(self.hmac_hex(payload), signature)


class ReceiptSigner:
    """Issues and verifies receipts under a single :class:`SigningKey`."""

    def __init__(self, key: SigningKey | None = None) -> None:
        self.key = key or SigningKey.generate()

    def issue(
        self,
        *,
        formula_id: str,
        formula_expr: str,
        inputs: tuple[ReceiptInput, ...],
        output: Decimal,
        unit: str = "USD",
        now: datetime | None = None,
    ) -> ProofReceipt:
        created_at = now or datetime.now(UTC)
        payload = {
            "v": RECEIPT_SCHEMA_VERSION,
            "formula_id": formula_id,
            "formula_expr": formula_expr,
            "inputs": [i.model_dump() for i in inputs],
            "output": output,
            "unit": unit,
            "created_at": created_at,
            "key_id": self.key.key_id,
        }
        payload_bytes = canonical_bytes(payload)
        receipt_id = hashlib.sha256(b"provenant-receipt:" + payload_bytes).hexdigest()[:16]
        return ProofReceipt(
            receipt_id=receipt_id,
            formula_id=formula_id,
            formula_expr=formula_expr,
            inputs=inputs,
            output=output,
            unit=unit,
            created_at=created_at,
            key_id=self.key.key_id,
            signature=self.key.hmac_hex(payload_bytes),
        )

    def verify(self, receipt: ProofReceipt) -> bool:
        """True iff the receipt was signed by our key and nothing was altered."""
        if receipt.key_id != self.key.key_id:
            return False
        if receipt.schema_version != RECEIPT_SCHEMA_VERSION:
            return False
        payload_bytes = canonical_bytes(receipt.signed_payload())
        expected_id = hashlib.sha256(b"provenant-receipt:" + payload_bytes).hexdigest()[:16]
        if not hmac.compare_digest(expected_id, receipt.receipt_id):
            return False
        return self.key.verify(payload_bytes, receipt.signature)


class ReceiptBook:
    """An immutable collection of receipts for one audit case.

    Every mutation returns a *new* book (see the immutability rule in the project
    coding guide) so a receipt set can be safely shared across the graph nodes
    that read it without any node mutating another's view.
    """

    __slots__ = ("_by_id", "_signer")

    def __init__(
        self,
        signer: ReceiptSigner,
        receipts: tuple[ProofReceipt, ...] = (),
    ) -> None:
        self._signer = signer
        self._by_id: dict[str, ProofReceipt] = {r.receipt_id: r for r in receipts}

    def add(self, receipt: ProofReceipt) -> ReceiptBook:
        return ReceiptBook(self._signer, (*self._by_id.values(), receipt))

    def get(self, receipt_id: str) -> ProofReceipt | None:
        return self._by_id.get(receipt_id)

    def is_valid(self, receipt_id: str) -> bool:
        receipt = self._by_id.get(receipt_id)
        return receipt is not None and self._signer.verify(receipt)

    def verify_all(self) -> bool:
        return all(self._signer.verify(r) for r in self._by_id.values())

    def __len__(self) -> int:
        return len(self._by_id)

    def __bool__(self) -> bool:
        # Always truthy; an empty book must not read as falsy via __len__.
        return True

    def __iter__(self):  # type: ignore[no-untyped-def]
        return iter(self._by_id.values())


def _keygen_cli() -> int:
    """`python -m provenant.core.receipts keygen` -> prints a fresh hex key."""
    if len(sys.argv) >= 2 and sys.argv[1] == "keygen":
        sys.stdout.write(os.urandom(32).hex() + "\n")
        return 0
    sys.stderr.write("usage: python -m provenant.core.receipts keygen\n")
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(_keygen_cli())
