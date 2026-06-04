"""Audit endpoints: start, stream (SSE), clarify, approve, fetch, receipt detail."""

from __future__ import annotations

import secrets
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from provenant.api.deps import get_runtime
from provenant.api.serialize import AuditView, ReceiptView, build_audit_view, build_receipt_view
from provenant.api.sse import stream_audit
from provenant.extract.synthetic import demo_bill
from provenant.guardrails import scrub_pii
from provenant.runtime import Runtime

router = APIRouter(prefix="/audits", tags=["audit"])

RuntimeDep = Annotated[Runtime, Depends(get_runtime)]


class StartRequest(BaseModel):
    upload: dict[str, Any] | None = None
    use_demo: bool = False
    provider_name: str | None = None


class StartResponse(BaseModel):
    thread_id: str
    case_id: str
    status: str


class ClarifyRequest(BaseModel):
    value: str = Field(min_length=1)


class ApproveRequest(BaseModel):
    approved: bool


def _view(runtime: Runtime, thread_id: str) -> AuditView:
    state = runtime.load(thread_id)
    if state is None:
        raise HTTPException(status_code=404, detail=f"unknown audit {thread_id}")
    return build_audit_view(state, runtime.engine.signer)


@router.post("/start", response_model=StartResponse)
def start_audit(body: StartRequest, runtime: RuntimeDep) -> StartResponse:
    upload = demo_bill().upload if (body.use_demo or body.upload is None) else body.upload
    if not isinstance(upload.get("lines"), list) or not upload["lines"]:
        raise HTTPException(status_code=422, detail="upload must contain a non-empty 'lines' list")

    thread_id = secrets.token_hex(8)
    case_id = f"case-{secrets.token_hex(4)}"
    # provider_name is the one document string that reaches the model (in the
    # letter-prose context); scrub PII out of it before it can (LLM02).
    provider = scrub_pii(body.provider_name or str(upload.get("provider", "the provider")))[0]
    state = runtime.start(
        thread_id=thread_id, case_id=case_id, upload=upload, provider_name=provider
    )
    return StartResponse(thread_id=thread_id, case_id=case_id, status=state.status)


@router.get("/{thread_id}/stream")
async def stream(thread_id: str, runtime: RuntimeDep, from_seq: int = 0) -> EventSourceResponse:
    return EventSourceResponse(stream_audit(runtime, thread_id, from_seq=from_seq))


@router.get("/{thread_id}", response_model=AuditView)
def get_audit(thread_id: str, runtime: RuntimeDep) -> AuditView:
    return _view(runtime, thread_id)


@router.post("/{thread_id}/clarify", response_model=StartResponse)
def clarify(thread_id: str, body: ClarifyRequest, runtime: RuntimeDep) -> StartResponse:
    try:
        state = runtime.resume(thread_id, clarification=body.value)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return StartResponse(thread_id=thread_id, case_id=state.case_id, status=state.status)


@router.post("/{thread_id}/approve", response_model=StartResponse)
def approve(thread_id: str, body: ApproveRequest, runtime: RuntimeDep) -> StartResponse:
    try:
        state = runtime.resume(thread_id, approved=body.approved)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return StartResponse(thread_id=thread_id, case_id=state.case_id, status=state.status)


@router.get("/{thread_id}/receipts/{receipt_id}", response_model=ReceiptView)
def get_receipt(thread_id: str, receipt_id: str, runtime: RuntimeDep) -> ReceiptView:
    state = runtime.load(thread_id)
    if state is None:
        raise HTTPException(status_code=404, detail=f"unknown audit {thread_id}")
    receipt = next((r for r in state.receipts if r.receipt_id == receipt_id), None)
    if receipt is None:
        raise HTTPException(status_code=404, detail=f"unknown receipt {receipt_id}")
    return build_receipt_view(receipt, runtime.engine.signer)
