"""Shared fixtures. A fixed signing key + clock make receipts and ledger entries
byte-for-byte reproducible across runs, which is what lets us assert on hashes."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta

import pytest

from provenant.core.compute import ComputeEngine
from provenant.core.receipts import ReceiptSigner, SigningKey

TEST_KEY_HEX = "00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff"


@pytest.fixture
def signing_key() -> SigningKey:
    return SigningKey.from_hex(TEST_KEY_HEX)


@pytest.fixture
def signer(signing_key: SigningKey) -> ReceiptSigner:
    return ReceiptSigner(signing_key)


@pytest.fixture
def engine(signer: ReceiptSigner) -> ComputeEngine:
    return ComputeEngine(signer)


@pytest.fixture
def fixed_now() -> datetime:
    return datetime(2026, 6, 4, 12, 0, 0, tzinfo=UTC)


@pytest.fixture
def tick_clock() -> Callable[[], datetime]:
    """A monotonic clock yielding one-second steps — deterministic ledger times."""
    start = datetime(2026, 6, 4, 12, 0, 0, tzinfo=UTC)
    counter = {"n": 0}

    def _clock() -> datetime:
        value = start + timedelta(seconds=counter["n"])
        counter["n"] += 1
        return value

    return _clock


@pytest.fixture
def tmp_runtime(tmp_path) -> Iterator[str]:  # type: ignore[no-untyped-def]
    yield str(tmp_path)
