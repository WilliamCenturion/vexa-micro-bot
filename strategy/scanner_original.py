"""Faithful port of VEXA Paper Lab Scanner Original entry/exit rules."""
from __future__ import annotations
from dataclasses import dataclass
import math
import pandas as pd

@dataclass(frozen=True)
class ExitResult:
    status: str
    reason: str
    entry_price: float | None = None
    exit_price: float | None = None
    entry_timestamp: int | None = None
    exit_timestamp: int | None = None
    gross_return_pct: float | None = None
    gross_r: float | None = None

def _finite(value):
    try:
        return value is not None and math.isfinite(float(value))
    except (TypeError, ValueError):
        return False

def evaluate_signal(signal: dict, candles: pd.DataFrame) -> ExitResult:
    """Wait for entry touch on post-signal candles; same-candle SL/TP resolves to SL."""
    for key in ("entry", "stop_loss", "take_profit", "candle_timestamp"):
        if not _finite(signal.get(key)):
            return ExitResult("INVALID", "missing_or_invalid_levels")
    direction = str(signal.get("direction", "")).upper()
    if direction not in ("LONG", "SHORT"):
        return ExitResult("INVALID", "invalid_direction")
    entry, stop, target = map(float, (signal["entry"], signal["stop_loss"], signal["take_profit"]))
    if min(entry, stop, target) <= 0:
        return ExitResult("INVALID", "non_positive_level")
    if direction == "LONG" and not stop < entry < target:
        return ExitResult("INVALID", "inconsistent_long_levels")
    if direction == "SHORT" and not target < entry < stop:
        return ExitResult("INVALID", "inconsistent_short_levels")
    required = {"timestamp", "open", "high", "low", "close"}
    if candles is None or candles.empty:
        return ExitResult("PENDING", "awaiting_entry_touch")
    if not required.issubset(candles.columns):
        return ExitResult("INVALID", "invalid_candle_schema")
    frame = candles.sort_values("timestamp").drop_duplicates("timestamp")
    frame = frame[frame["timestamp"].astype("int64") > int(signal["candle_timestamp"])]
    filled_at = None
    for c in frame.itertuples(index=False):
        high, low = float(c.high), float(c.low)
        if filled_at is None:
            if not low <= entry <= high:
                continue
            filled_at = int(c.timestamp)
        stop_hit = low <= stop if direction == "LONG" else high >= stop
        target_hit = high >= target if direction == "LONG" else low <= target
        if stop_hit:
            reason, exit_price = ("STOP_AMBIGUOUS_CONSERVATIVE" if target_hit else "STOP"), stop
        elif target_hit:
            reason, exit_price = "TAKE_PROFIT", target
        else:
            continue
        pnl = exit_price-entry if direction == "LONG" else entry-exit_price
        return ExitResult("CLOSED", reason, entry, exit_price, filled_at,
                          int(c.timestamp), pnl/entry*100, pnl/abs(entry-stop))
    if filled_at is None:
        return ExitResult("PENDING", "awaiting_entry_touch")
    return ExitResult("OPEN", "entry_filled_no_exit", entry_price=entry,
                      entry_timestamp=filled_at)
