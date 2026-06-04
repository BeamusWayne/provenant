"""MCP server — Provenant's audit tools as reusable, permissioned context.

Exposes four context tools plus a full-pipeline ``audit_bill`` (five in total) so
another agent (Claude, ChatGPT, …) can use Provenant as a *verifiable* context
source rather than re-deriving numbers itself:

* ``extract_lineitems`` — parse an uploaded bill into typed line items.
* ``fetch_rule`` — retrieve relevant, cited billing rules.
* ``recompute`` — compute a figure deterministically and return a signed receipt
  (the calling model is told to use this *instead of* doing arithmetic).
* ``verify_receipt`` — check a receipt's signature and provenance.

Plus ``audit_bill`` to run the whole pipeline. The tool *logic* lives in
:class:`ProvenantTools` (importable and testable without the optional ``mcp``
package); :func:`build_mcp_server` lazily wraps it in a FastMCP server.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from provenant.core.compute import ComputeEngine, Operand
from provenant.core.display_contract import VerifiedFigure
from provenant.core.receipts import ProofReceipt
from provenant.extract.extractor import extract
from provenant.retrieval import LocalRuleRetriever, build_retriever
from provenant.rules.base import RulePack
from provenant.rules.runner import run_audit
from provenant.verify.verifier import verify_report

__all__ = ["ProvenantTools", "build_mcp_server", "build_tools", "main"]


@dataclass(slots=True)
class ProvenantTools:
    engine: ComputeEngine
    packs: tuple[RulePack, ...]
    retriever: LocalRuleRetriever
    tolerance: Decimal

    def extract_lineitems(self, upload: dict[str, Any]) -> dict[str, Any]:
        casefile = extract(upload, case_id="mcp")
        return {
            "doc_type": casefile.doc_type,
            "currency": casefile.currency,
            "min_confidence": casefile.min_confidence(),
            "line_items": [
                {
                    "line_id": li.line_id,
                    "code": li.code,
                    "description": li.description,
                    "qty": li.qty.raw,
                    "unit_price": li.unit_price.raw,
                    "amount": li.amount.raw,
                    "min_confidence": li.min_confidence(),
                }
                for li in casefile.line_items
            ],
        }

    def fetch_rule(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        return [
            {
                "rule_id": r.rule.rule_id,
                "pack": r.rule.pack,
                "pack_version": r.rule.pack_version,
                "title": r.rule.title,
                "source": r.rule.source,
                "text": r.rule.text,
                "score": round(r.score, 4),
            }
            for r in self.retriever.query(query, top_k=top_k)
        ]

    def recompute(self, formula_id: str, operands: list[dict[str, Any]]) -> dict[str, Any]:
        ops = [
            Operand(
                name=o["name"],
                value=str(o["value"]),  # stringify so JSON numbers never become floats
                origin=o.get("origin", "source"),
                source_span_id=o.get("source_span_id"),
                derived_from_receipt_id=o.get("derived_from_receipt_id"),
            )
            for o in operands
        ]
        result = self.engine.compute(formula_id, ops)
        return result.receipt.model_dump(mode="json")

    def verify_receipt(self, receipt: dict[str, Any]) -> dict[str, Any]:
        parsed = ProofReceipt.model_validate(receipt)
        return {
            "verified": self.engine.signer.verify(parsed),
            "formula_id": parsed.formula_id,
            "output": str(parsed.output),
        }

    def audit_bill(self, upload: dict[str, Any]) -> dict[str, Any]:
        casefile = extract(upload, case_id="mcp")
        result = run_audit(casefile, self.engine, self.packs, tolerance=self.tolerance)
        verification = verify_report(result.report, result.book)
        total = result.report.present_total(result.book)
        return {
            "findings": [
                {
                    "type": f.type,
                    "title": f.title,
                    "explanation": f.explanation,
                    "overcharge": (
                        f.delta.display if isinstance(f.delta, VerifiedFigure) else None
                    ),
                    "receipt_id": (
                        f.delta.receipt_id if isinstance(f.delta, VerifiedFigure) else None
                    ),
                    "citation": (f.citation.title if f.citation else None),
                }
                for f in result.report.present(result.book)
            ],
            "total_overcharge": total.display if isinstance(total, VerifiedFigure) else None,
            "book_intact": verification.book_intact,
            "receipts": len(result.book),
        }


def build_tools() -> ProvenantTools:
    from provenant.runtime import build_runtime

    runtime = build_runtime()
    return ProvenantTools(
        engine=runtime.engine,
        packs=runtime.packs,
        retriever=build_retriever(runtime.packs),
        tolerance=Decimal(runtime.settings.rules.reconciliation_tolerance_usd),
    )


def build_mcp_server() -> Any:  # returns a FastMCP instance
    from mcp.server.fastmcp import FastMCP

    tools = build_tools()
    server = FastMCP(
        "provenant",
        instructions=(
            "Audit itemized bills. Every figure must be a signed Proof Receipt — do NOT "
            "do arithmetic yourself; call `recompute` and cite the receipt id."
        ),
    )
    server.tool()(tools.extract_lineitems)
    server.tool()(tools.fetch_rule)
    server.tool()(tools.recompute)
    server.tool()(tools.verify_receipt)
    server.tool()(tools.audit_bill)
    return server


def main() -> None:  # pragma: no cover - requires the 'mcp' extra + a transport
    build_mcp_server().run()


if __name__ == "__main__":  # pragma: no cover
    main()
