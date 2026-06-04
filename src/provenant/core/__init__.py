"""The trust kernel: exact money, signed Proof Receipts, the deterministic
compute engine, the display contract, and the hash-chained audit ledger.

Everything in this package is pure Python with no heavy dependencies and is the
part of Provenant that must be correct above all else — it is what the product's
central claim ("every number is provable") reduces to.
"""

from __future__ import annotations

from provenant.core.compute import ComputeEngine, ComputeError, ComputeResult, Operand
from provenant.core.display_contract import (
    PresentedFigure,
    QuarantinedFigure,
    VerifiedFigure,
    present,
    present_claim,
)
from provenant.core.ledger import AuditLedger, JsonlLedgerStore, LedgerEntry, MemoryLedgerStore
from provenant.core.money import D, MoneyError, canonical_bytes, quantize_money
from provenant.core.receipts import (
    ProofReceipt,
    ReceiptBook,
    ReceiptInput,
    ReceiptSigner,
    SigningKey,
    SourceSpan,
)

__all__ = [
    "AuditLedger",
    "ComputeEngine",
    "ComputeError",
    "ComputeResult",
    "D",
    "JsonlLedgerStore",
    "LedgerEntry",
    "MemoryLedgerStore",
    "MoneyError",
    "Operand",
    "PresentedFigure",
    "ProofReceipt",
    "QuarantinedFigure",
    "ReceiptBook",
    "ReceiptInput",
    "ReceiptSigner",
    "SigningKey",
    "SourceSpan",
    "VerifiedFigure",
    "canonical_bytes",
    "present",
    "present_claim",
    "quantize_money",
]
