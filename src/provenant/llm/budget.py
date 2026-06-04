"""Per-session token + cost budget with a hard kill-switch (OWASP LLM10).

Unbounded consumption is a real production failure: a looping agent can run a
token bill to the moon. The budget is checked *before* a call is dispatched
(refusing to start a request that cannot be afforded) and updated *after*. When
exhausted it raises :class:`BudgetExceededError`, which the graph surfaces as a
stopped run rather than a runaway one. The live remaining balance feeds the
cockpit's cost meter as a user-facing trust widget.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

__all__ = ["BudgetExceededError", "SessionBudget"]


class BudgetExceededError(RuntimeError):
    """Raised when a call would exceed the session's token or cost ceiling."""


@dataclass
class SessionBudget:
    """Mutable running tally for one audit session."""

    max_cost_usd: Decimal
    max_tokens: int
    spent_usd: Decimal = field(default_factory=lambda: Decimal("0"))
    spent_tokens: int = 0
    calls: int = 0

    @property
    def remaining_usd(self) -> Decimal:
        return max(Decimal("0"), self.max_cost_usd - self.spent_usd)

    @property
    def remaining_tokens(self) -> int:
        return max(0, self.max_tokens - self.spent_tokens)

    def check(self, *, estimated_cost: Decimal = Decimal("0"), estimated_tokens: int = 0) -> None:
        """Refuse to start a call that is unaffordable.

        Forward-looking: a call is rejected if the budget is already exhausted OR if
        admitting the pending call's *worst-case* spend would exceed the ceiling, so
        the ceiling is a hard per-call bound rather than a retroactive one.
        """
        projected_cost = self.spent_usd + estimated_cost
        if self.spent_usd >= self.max_cost_usd or projected_cost > self.max_cost_usd:
            raise BudgetExceededError(
                f"session cost budget would be exceeded: spent ${self.spent_usd} + "
                f"est ${estimated_cost} of ${self.max_cost_usd}"
            )
        projected_tokens = self.spent_tokens + estimated_tokens
        if self.spent_tokens >= self.max_tokens or projected_tokens > self.max_tokens:
            raise BudgetExceededError(
                f"session token budget would be exceeded: {self.spent_tokens} + "
                f"est {estimated_tokens} of {self.max_tokens}"
            )

    def charge(self, tokens: int, cost_usd: Decimal) -> None:
        self.spent_tokens += tokens
        self.spent_usd += cost_usd
        self.calls += 1

    def hydrate(self, snapshot: dict[str, str | int | float]) -> None:
        """Restore prior spend from a saved snapshot so the meter is cumulative
        across a resumed (post-interrupt, post-restart) session."""
        self.spent_usd = Decimal(str(snapshot.get("spent_usd", "0")))
        self.spent_tokens = int(snapshot.get("spent_tokens", 0))
        self.calls = int(snapshot.get("calls", 0))

    def snapshot(self) -> dict[str, str | int | float]:
        """A JSON-friendly view for the cost meter."""
        return {
            "spent_usd": str(self.spent_usd.quantize(Decimal("0.0001"))),
            "max_cost_usd": str(self.max_cost_usd.quantize(Decimal("0.01"))),
            "spent_tokens": self.spent_tokens,
            "max_tokens": self.max_tokens,
            "calls": self.calls,
            "fraction_used": float(
                (self.spent_usd / self.max_cost_usd) if self.max_cost_usd else Decimal(0)
            ),
        }
