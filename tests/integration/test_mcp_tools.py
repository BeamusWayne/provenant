"""MCP tool logic (no `mcp` package needed) — including a receipt JSON round-trip."""

from __future__ import annotations

from decimal import Decimal

import pytest

from provenant.core.compute import ComputeEngine
from provenant.core.receipts import ReceiptSigner, SigningKey
from provenant.extract.synthetic import demo_bill
from provenant.mcp.server import ProvenantTools
from provenant.retrieval import build_retriever
from provenant.rules.registry import load_packs

pytestmark = pytest.mark.integration


@pytest.fixture
def tools() -> ProvenantTools:
    packs = load_packs(["universal", "medical_ncci"])
    engine = ComputeEngine(ReceiptSigner(SigningKey.from_hex("ab" * 32)))
    return ProvenantTools(
        engine=engine, packs=packs, retriever=build_retriever(packs), tolerance=Decimal("0.005")
    )


def test_extract_lineitems(tools: ProvenantTools) -> None:
    out = tools.extract_lineitems(demo_bill().upload)
    assert out["doc_type"] == "medical_bill"
    assert len(out["line_items"]) >= 5


def test_fetch_rule(tools: ProvenantTools) -> None:
    rules = tools.fetch_rule("unbundling metabolic panel", top_k=3)
    assert rules and rules[0]["pack"] == "medical_ncci"


def test_recompute_then_verify_roundtrip(tools: ProvenantTools) -> None:
    receipt = tools.recompute(
        "line_total",
        [
            {"name": "qty", "value": "2", "source_span_id": "line:1:qty"},
            {"name": "unit_price", "value": "5.00", "source_span_id": "line:1:unit_price"},
        ],
    )
    assert receipt["output"] == "10.00"
    # The JSON dict round-trips back through the verifier with its signature intact.
    verdict = tools.verify_receipt(receipt)
    assert verdict["verified"] is True
    assert verdict["output"] == "10.00"


def test_verify_rejects_tampered_receipt(tools: ProvenantTools) -> None:
    receipt = tools.recompute(
        "line_total",
        [
            {"name": "qty", "value": "2", "source_span_id": "line:1:qty"},
            {"name": "unit_price", "value": "5.00", "source_span_id": "line:1:unit_price"},
        ],
    )
    receipt["output"] = "9999.00"  # tamper
    assert tools.verify_receipt(receipt)["verified"] is False


def test_audit_bill(tools: ProvenantTools) -> None:
    out = tools.audit_bill(demo_bill().upload)
    assert out["total_overcharge"] == "$233.00"
    assert out["book_intact"] is True
    assert any(f["type"] == "unbundling_violation" for f in out["findings"])
