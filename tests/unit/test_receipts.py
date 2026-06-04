"""Proof Receipt signing, verification, tamper detection, and book immutability."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from provenant.core.receipts import (
    ReceiptBook,
    ReceiptInput,
    ReceiptSigner,
    SigningKey,
)


def _make_receipt(signer: ReceiptSigner, now: datetime, output: str = "10.00"):  # type: ignore[no-untyped-def]
    return signer.issue(
        formula_id="line_total",
        formula_expr="qty * unit_price",
        inputs=(
            ReceiptInput(name="qty", value=Decimal("2"), source_span_id="line:1:qty"),
            ReceiptInput(
                name="unit_price", value=Decimal("5.00"), source_span_id="line:1:unit_price"
            ),
        ),
        output=Decimal(output),
        now=now,
    )


def test_issue_and_verify_roundtrip(signer: ReceiptSigner, fixed_now: datetime) -> None:
    receipt = _make_receipt(signer, fixed_now)
    assert signer.verify(receipt) is True
    assert receipt.output == Decimal("10.00")
    assert len(receipt.receipt_id) == 16


def test_receipt_is_content_addressed(signer: ReceiptSigner, fixed_now: datetime) -> None:
    a = _make_receipt(signer, fixed_now)
    b = _make_receipt(signer, fixed_now)
    assert a.receipt_id == b.receipt_id  # same inputs+time -> same id
    assert a.signature == b.signature


def test_tampered_output_fails_verification(signer: ReceiptSigner, fixed_now: datetime) -> None:
    receipt = _make_receipt(signer, fixed_now)
    forged = receipt.model_copy(update={"output": Decimal("9999.00")})
    assert signer.verify(forged) is False


def test_tampered_input_fails_verification(signer: ReceiptSigner, fixed_now: datetime) -> None:
    receipt = _make_receipt(signer, fixed_now)
    forged_inputs = (
        receipt.inputs[0].model_copy(update={"value": Decimal("999")}),
        receipt.inputs[1],
    )
    forged = receipt.model_copy(update={"inputs": forged_inputs})
    assert signer.verify(forged) is False


def test_wrong_key_cannot_verify(fixed_now: datetime) -> None:
    signer_a = ReceiptSigner(SigningKey.from_hex("aa" * 32))
    signer_b = ReceiptSigner(SigningKey.from_hex("bb" * 32))
    receipt = _make_receipt(signer_a, fixed_now)
    assert signer_b.verify(receipt) is False


def test_signing_key_rejects_short_key() -> None:
    import pytest

    with pytest.raises(ValueError, match="at least 32 bytes"):
        SigningKey(b"too-short")


def test_receiptbook_add_is_immutable(signer: ReceiptSigner, fixed_now: datetime) -> None:
    book = ReceiptBook(signer)
    receipt = _make_receipt(signer, fixed_now)
    book2 = book.add(receipt)
    assert len(book) == 0  # original untouched
    assert len(book2) == 1
    assert book2.get(receipt.receipt_id) is receipt


def test_receiptbook_verify_all_and_is_valid(signer: ReceiptSigner, fixed_now: datetime) -> None:
    receipt = _make_receipt(signer, fixed_now)
    book = ReceiptBook(signer).add(receipt)
    assert book.verify_all() is True
    assert book.is_valid(receipt.receipt_id) is True
    assert book.is_valid("nonexistent") is False


def test_empty_receiptbook_is_truthy(signer: ReceiptSigner) -> None:
    # Mirror of the ledger guard: an empty book must not read as falsy.
    assert bool(ReceiptBook(signer)) is True


def test_receiptbook_detects_tampered_member(signer: ReceiptSigner, fixed_now: datetime) -> None:
    receipt = _make_receipt(signer, fixed_now)
    forged = receipt.model_copy(update={"output": Decimal("0.01")})
    book = ReceiptBook(signer, (forged,))
    assert book.verify_all() is False
    assert book.is_valid(forged.receipt_id) is False
