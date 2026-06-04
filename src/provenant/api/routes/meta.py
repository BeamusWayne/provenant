"""Metadata endpoints: the demo bill and the active rule packs."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from provenant.extract.synthetic import demo_bill
from provenant.rules.registry import available_packs

router = APIRouter(tags=["meta"])


@router.get("/demo-bill")
def get_demo_bill() -> dict[str, Any]:
    bill = demo_bill()
    return {
        "name": bill.name,
        "upload": bill.upload,
        "expected_overcharge": str(bill.expected_total_overcharge),
        "has_prompt_injection": bill.has_prompt_injection,
    }


@router.get("/rule-packs")
def get_rule_packs() -> dict[str, list[str]]:
    return {"packs": list(available_packs())}
