"""Dynamic order sizing; no account balance is hardcoded."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Allocation:
    margin_usd: float
    notional_usd: float
    leverage: float

def calculate_allocation(available_balance_usd: float, target_margin_usd: float = 2.0,
                         leverage: float = 10.0, max_balance_fraction: float = 0.50,
                         reserve_fraction: float = 0.50, exchange_min_margin_usd: float = 0.0):
    if min(available_balance_usd, target_margin_usd, leverage, max_balance_fraction,
           reserve_fraction, exchange_min_margin_usd) < 0 or leverage <= 0:
        raise ValueError("Invalid sizing inputs")
    if max_balance_fraction > 1 or reserve_fraction > 1:
        raise ValueError("Fractions must be <= 1")
    spend_fraction = min(max_balance_fraction, 1 - reserve_fraction)
    margin = min(target_margin_usd, available_balance_usd * spend_fraction)
    if margin <= 0 or margin < exchange_min_margin_usd:
        return None
    return Allocation(round(margin, 8), round(margin * leverage, 8), leverage)
