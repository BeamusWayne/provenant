"""Exact monetary arithmetic and deterministic canonical serialization.

Two invariants live here, and the rest of the system depends on them:

1. **Money is never a float.** Every amount is a :class:`decimal.Decimal`.
   Floats are rejected at the boundary (``3 * 0.1 != 0.3`` is exactly the class
   of bug an audit tool must never commit). Construct amounts with :func:`D`.

2. **Serialization is canonical.** A Proof Receipt is only as trustworthy as the
   bytes its signature covers, so we need one — and only one — byte string for a
   given logical value, stable across processes and Python versions.
   :func:`canonical_bytes` provides it.
"""

from __future__ import annotations

import json
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

__all__ = ["D", "MoneyError", "canonical_bytes", "canonical_json", "quantize_money"]

# Two decimal places is the display/comparison grid for currency. Intermediate
# results (e.g. a pre-rounding tax base) keep full precision; only the figures we
# compare against a bill's printed amounts are quantized, with TOLERANCE slack.
_CENTS = Decimal("0.01")


class MoneyError(ValueError):
    """Raised when a value cannot be coerced into an exact monetary amount."""


def D(value: str | int | Decimal) -> Decimal:
    """Coerce ``value`` into an exact :class:`Decimal`.

    ``float`` is intentionally *rejected*: binary floats cannot represent most
    decimal cents, and silently accepting them would let imprecision leak into a
    signed receipt. Callers holding a float must convert explicitly via ``str``
    and own that decision.
    """
    if isinstance(value, bool):  # bool is an int subclass; never a money value
        raise MoneyError(f"refusing to treat bool {value!r} as money")
    if isinstance(value, float):
        raise MoneyError(
            f"refusing float {value!r}: floats are not exact. "
            f"Pass a str like '{value}' or a Decimal."
        )
    try:
        return Decimal(value)
    except (InvalidOperation, ValueError) as exc:
        raise MoneyError(f"not a valid decimal amount: {value!r}") from exc


def quantize_money(amount: Decimal) -> Decimal:
    """Round to cents using banker-free half-up rounding (what humans expect)."""
    return amount.quantize(_CENTS, rounding=ROUND_HALF_UP)


def _default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        # Normalize so that Decimal('1.50') and Decimal('1.5') sign identically,
        # while preserving exactness. ``normalize`` drops trailing zeros; we then
        # render via a plain (non-scientific) string.
        return _decimal_str(obj)
    if isinstance(obj, datetime):
        return obj.astimezone().isoformat() if obj.tzinfo else obj.isoformat()
    if isinstance(obj, (set, frozenset)):
        return sorted(obj)
    raise TypeError(f"cannot canonicalize {type(obj).__name__}")


def _decimal_str(value: Decimal) -> str:
    """Render a Decimal as a stable, non-scientific, trailing-zero-free string."""
    normalized = value.normalize()
    # ``normalize`` can yield scientific notation (e.g. Decimal('1E+2')); expand it.
    _sign, _digits, exponent = normalized.as_tuple()
    if not isinstance(exponent, int):  # 'n', 'N', 'F' for special values
        return str(normalized)
    if exponent >= 0:
        formatted = normalized.quantize(Decimal(1)) if exponent == 0 else normalized
        return f"{formatted:f}"
    return f"{normalized:f}"


def canonical_bytes(obj: Any) -> bytes:
    """Deterministic UTF-8 bytes for ``obj`` — the substrate every signature covers.

    Keys are sorted, whitespace is stripped, Decimals and datetimes have a single
    canonical form. The same logical object always yields the same bytes.
    """
    return json.dumps(
        obj,
        default=_default,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def canonical_json(obj: Any) -> str:
    """Human-readable canonical JSON (same ordering as :func:`canonical_bytes`)."""
    return json.dumps(obj, default=_default, sort_keys=True, indent=2, ensure_ascii=False)
