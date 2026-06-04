"""Token pricing — so a cost can be attributed to every call, even offline.

The replay provider does not hit a paid API, but the cockpit's cost meter still
shows an *estimated* spend (tokens × list price) so the budget kill-switch is
demonstrable without burning real money. Prices are USD per 1,000,000 tokens and
are clearly labelled estimates; the LiteLLM path uses the provider's reported
cost when available and falls back to this table otherwise.
"""

from __future__ import annotations

from decimal import Decimal

__all__ = ["estimate_cost", "price_for"]

# (input_per_mtok, output_per_mtok) in USD. Representative June-2026 list prices.
_PRICES: dict[str, tuple[str, str]] = {
    "replay": ("3.00", "15.00"),  # priced like a mid-tier model for a realistic meter
    "anthropic/claude-sonnet-4-6": ("3.00", "15.00"),
    "anthropic/claude-opus-4-8": ("5.00", "25.00"),
    "anthropic/claude-haiku-4-5": ("0.80", "4.00"),
    "openai/gpt-4o": ("2.50", "10.00"),
    "openai/gpt-4o-mini": ("0.15", "0.60"),
    "qwen/qwen2.5-72b": ("0.40", "1.20"),
    "deepseek/deepseek-chat": ("0.27", "1.10"),
}

_DEFAULT = ("1.00", "3.00")


def price_for(model: str) -> tuple[Decimal, Decimal]:
    raw = _PRICES.get(model, _DEFAULT)
    return Decimal(raw[0]), Decimal(raw[1])


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> Decimal:
    in_price, out_price = price_for(model)
    million = Decimal(1_000_000)
    cost = (Decimal(prompt_tokens) * in_price + Decimal(completion_tokens) * out_price) / million
    return cost.quantize(Decimal("0.0001"))
