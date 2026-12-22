# Scanner Original parity

The Micro Bot strategy module ports the rules in `vexa-paper-lab/src/simulator.py` and `docs/SCANNER_ORIGINAL_RULES.md`:

- Signal levels are supplied by the original Scanner: entry, stop-loss, take-profit, direction and signal candle timestamp.
- Candles from the signal candle itself are excluded; only later candles are evaluated.
- An entry is considered filled only when a later candle range touches the stored entry price.
- After entry, LONG and SHORT exits use the stored stop and target.
- If stop and target are both touched in one OHLC candle, stop wins (conservative ambiguity handling).
- No forced close at the latest candle and no invented partial take-profit logic.

The Paper Lab's first-version cost defaults are zero and its output is percentage return per unit. This bot module currently returns gross percentage/R only. It is not evidence of net profitability. Before live activation, add venue fees, slippage, funding, exchange precision/minimum checks, protective stop/TP placement, reconciliation, idempotency and kill switch.
