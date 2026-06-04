"""The local hybrid retriever surfaces the right rule for a query."""

from __future__ import annotations

from provenant.retrieval import build_retriever
from provenant.rules.registry import load_packs

_PACKS = load_packs(["universal", "medical_ncci"])


def test_unbundling_query_retrieves_ncci_rule() -> None:
    retriever = build_retriever(_PACKS)
    results = retriever.query("metabolic panel unbundling bundled codes", top_k=3)
    assert results
    top = results[0].rule
    assert top.pack == "medical_ncci"
    assert "80053" in (*top.keywords, top.rule_id)


def test_line_math_query_retrieves_universal_rule() -> None:
    retriever = build_retriever(_PACKS)
    results = retriever.query("quantity times unit price line amount arithmetic", top_k=3)
    assert results[0].rule.rule_id == "universal.line_math"


def test_scores_are_ordered() -> None:
    retriever = build_retriever(_PACKS)
    results = retriever.query("duplicate charge billed twice", top_k=5)
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)


def test_empty_corpus_returns_nothing() -> None:
    retriever = build_retriever(())
    assert retriever.query("anything") == ()
