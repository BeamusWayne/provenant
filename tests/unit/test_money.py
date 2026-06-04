"""Money exactness and canonical-serialization stability."""

from __future__ import annotations

from decimal import Decimal

import pytest

from provenant.core.money import D, MoneyError, canonical_bytes, quantize_money


def test_d_accepts_str_int_decimal() -> None:
    assert D("12.34") == Decimal("12.34")
    assert D(5) == Decimal(5)
    assert D(Decimal("1.005")) == Decimal("1.005")


def test_d_rejects_float() -> None:
    with pytest.raises(MoneyError):
        D(0.1)  # type: ignore[arg-type]


def test_d_rejects_bool() -> None:
    with pytest.raises(MoneyError):
        D(True)  # type: ignore[arg-type]


def test_d_rejects_garbage() -> None:
    with pytest.raises(MoneyError):
        D("not-a-number")


def test_canonical_bytes_is_key_order_independent() -> None:
    a = canonical_bytes({"b": 1, "a": 2})
    b = canonical_bytes({"a": 2, "b": 1})
    assert a == b


def test_canonical_bytes_decimal_is_normalized() -> None:
    # 1.50 and 1.5 are the same money; they must canonicalize identically.
    assert canonical_bytes(Decimal("1.50")) == canonical_bytes(Decimal("1.5"))


def test_canonical_bytes_decimal_not_scientific() -> None:
    # A large round number must not leak into 1E+2 form.
    assert canonical_bytes(Decimal("100")) == b'"100"'


def test_canonical_bytes_rejects_unknown_type() -> None:
    with pytest.raises(TypeError):
        canonical_bytes(object())


def test_quantize_money_half_up() -> None:
    assert quantize_money(Decimal("1.005")) == Decimal("1.01")
    assert quantize_money(Decimal("1.004")) == Decimal("1.00")
