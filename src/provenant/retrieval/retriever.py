"""Local hybrid retriever over the rule-pack corpus (agentic RAG, offline).

Combines lexical BM25 with a cosine over a deterministic *hashed* embedding, so
it captures both exact-term and rough-semantic matches without downloading a
model or running a vector service. ``PROVENANT_RETRIEVAL__BACKEND=qdrant`` is the
documented path to swap this for a Qdrant hybrid + cross-encoder rerank in
production; the local backend keeps the default install and tests self-contained.
"""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from provenant.rules.base import Rule, RulePack

__all__ = ["LocalRuleRetriever", "RetrievedRule", "build_retriever"]

_EMBED_DIM = 256
_TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True, slots=True)
class RetrievedRule:
    rule: Rule
    score: float
    bm25: float
    cosine: float


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _hashed_embedding(tokens: list[str], dim: int = _EMBED_DIM) -> list[float]:
    vec = [0.0] * dim
    for token in tokens:
        bucket = int(hashlib.sha256(token.encode()).hexdigest(), 16) % dim
        vec[bucket] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


class LocalRuleRetriever:
    def __init__(self, rules: tuple[Rule, ...]) -> None:
        self.rules = rules
        self._doc_tokens = [_tokenize(r.as_document()) for r in rules]
        self._bm25 = BM25Okapi(self._doc_tokens) if rules else None
        self._embeds = [_hashed_embedding(toks) for toks in self._doc_tokens]

    def query(self, text: str, *, top_k: int = 5, alpha: float = 0.6) -> tuple[RetrievedRule, ...]:
        """Return the ``top_k`` rules for ``text``. ``alpha`` weights BM25 vs cosine."""
        if self._bm25 is None or not self.rules:
            return ()
        q_tokens = _tokenize(text)
        bm25_scores = self._bm25.get_scores(q_tokens)
        q_embed = _hashed_embedding(q_tokens)
        cosines = [_cosine(q_embed, e) for e in self._embeds]
        max_bm = max(bm25_scores) or 1.0

        ranked = [
            RetrievedRule(
                rule=rule,
                score=alpha * (bm25_scores[i] / max_bm) + (1 - alpha) * cosines[i],
                bm25=float(bm25_scores[i]),
                cosine=cosines[i],
            )
            for i, rule in enumerate(self.rules)
        ]
        ranked.sort(key=lambda r: r.score, reverse=True)
        return tuple(ranked[:top_k])


def build_retriever(packs: tuple[RulePack, ...]) -> LocalRuleRetriever:
    rules = tuple(rule for pack in packs for rule in pack.rules())
    return LocalRuleRetriever(rules)
