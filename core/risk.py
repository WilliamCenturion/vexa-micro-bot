"""Portfolio-level guards applied before any order can be submitted."""
from dataclasses import dataclass
from math import isfinite
from core.sizing import calculate_allocation


@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    reason: str
    allocation: object | None = None


def approve_new_position(*, available_balance_usd: float, open_margin_usd: float,
                         open_positions: int, open_orders_count: int = 0,
                         target_margin_usd: float = 2.0, leverage: float = 10.0,
                         max_positions: int = 3, max_total_margin_fraction: float = 0.50,
                         reserve_fraction: float = 0.50,
                         exchange_min_margin_usd: float = 0.0) -> RiskDecision:
    values = (available_balance_usd, open_margin_usd, open_positions, open_orders_count,
              target_margin_usd, leverage, max_positions, max_total_margin_fraction,
              reserve_fraction, exchange_min_margin_usd)
    if any(not isfinite(float(v)) for v in values):
        raise ValueError("Risk inputs must be finite numbers")
    if any(float(v) < 0 for v in values):
        raise ValueError("Risk inputs cannot be negative")
    if leverage <= 0 or max_positions <= 0:
        raise ValueError("Leverage and max_positions must be positive")
    if max_total_margin_fraction > 1 or reserve_fraction > 1:
        raise ValueError("Risk fractions must be <= 1")
    if open_orders_count:
        return RiskDecision(False, "open_orders_present_reconcile_before_new_entry")
    if open_positions >= max_positions:
        return RiskDecision(False, "max_concurrent_positions")
    if available_balance_usd <= 0:
        return RiskDecision(False, "no_available_balance")
    equity = available_balance_usd + open_margin_usd
    portfolio_cap = equity * min(max_total_margin_fraction, 1.0 - reserve_fraction)
    remaining_cap = portfolio_cap - open_margin_usd
    if remaining_cap <= 0:
        return RiskDecision(False, "portfolio_margin_cap")
    allocation = calculate_allocation(
        available_balance_usd=available_balance_usd,
        target_margin_usd=min(target_margin_usd, remaining_cap),
        leverage=leverage,
        max_balance_fraction=1.0,
        reserve_fraction=0.0,
        exchange_min_margin_usd=exchange_min_margin_usd,
    )
    if allocation is None:
        return RiskDecision(False, "below_exchange_minimum_or_no_capacity")
    return RiskDecision(True, "approved", allocation)
