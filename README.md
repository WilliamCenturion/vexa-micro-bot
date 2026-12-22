# VEXA Micro Bot

Independent Hyperliquid microtrading bot project. The VEXA Scanner and VEXA Paper Lab are not modified.

## Implemented
- Public Hyperliquid OHLCV candle reader (closed candles only).
- Read-only account snapshot, open-position and open-order retrieval.
- Read-only Supabase opportunity ingestion from the Scanner.
- One-shot and continuous decision loops that emit reviewable order plans without submitting orders.
- Scanner Original strategy port based on the Paper Lab's stored entry, stop, target, direction and signal-candle timestamp.
- Entry-touch rule; candles at or before the signal candle are excluded.
- Conservative resolution when stop and target are both touched in one candle.
- Dynamic per-order margin sizing from runtime available balance.
- Portfolio guard for concurrent-position count, aggregate margin cap and open-order blocking.
- Hyperliquid metadata-based size/price precision and per-asset leverage validation.
- SQLite signal idempotency, persistent manual kill switch, daily realized-loss and consecutive-loss guards (closed-trade PnL must be recorded by a trusted execution/reconciliation component).
- Hyperliquid SDK adapter and a guarded limit-order entry point (not production-ready).

## Design goals
- Continuous monitoring of markets and strategy opportunities.
- LONG and SHORT, with multiple simultaneous positions when portfolio limits allow.
- Runtime account balance; never hardcode the user's current balance.
- Indicative target margin around USD 2 per order, dynamically reduced when free collateral or risk limits require it.
- Gross target-return parameter; report actual net PnL only after fees, funding and slippage are integrated.

## Live integration status
Live order submission is disabled by default. The current order wrapper is only a scaffold and must not be enabled for mainnet. Before live execution, still implement and test minimum-notional validation, exchange order/position/fill reconciliation, automated recording of closed-trade PnL, protective stop and take-profit orchestration, partial-fill handling, fee/funding/slippage accounting, and production-grade durable storage/monitoring. SQLite persistence only survives restarts when BOT_STATE_DB points to durable storage; ephemeral hosting filesystems are not sufficient. The order path remains disabled unless explicitly enabled, and must not be enabled until the full testnet lifecycle is proven.

Never commit `.env`, private keys or wallet seed phrases. Store credentials only in deployment secrets.

## Setup
1. `python -m venv .venv`
2. Activate the environment.
3. `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and keep credentials local.
5. Set `SCANNER_SUPABASE_URL` and a read-only `SCANNER_SUPABASE_ANON_KEY` in `.env`.
6. Run `pytest`.
7. Run one read-only cycle with `python run_cycle.py`, or monitor continuously with `python run_continuous.py`.

The VEXA Scanner and Paper Lab repositories remain untouched. Strategy details and parity notes are in `docs/PAPER_LAB_PARITY.md`.

## Control panel (read-only)

The Streamlit control panel entry point is `control_app.py`. To run locally:

```bash
streamlit run control_app.py
```

For hosting, create a Streamlit Community Cloud app connected to this repository, set the main file to `control_app.py`, and add the following values under the app Secrets. Do not commit secrets to Git:

```toml
VEXA_CONTROL_PASSWORD = "use-a-long-unique-password"
HYPERLIQUID_ACCOUNT_ADDRESS = "0x...your-public-account-address..."
HYPERLIQUID_TESTNET = "true"
SCANNER_SUPABASE_URL = "https://...supabase.co"
SCANNER_SUPABASE_ANON_KEY = "your-read-only-anon-key"
POLL_SECONDS = "30"
```

The password protects the control page. Keep Hyperliquid on testnet. The current panel starts and stops only the read-only signal monitor; it does not submit, cancel, or close exchange orders. The hosting process must remain active for monitoring to continue. Confirm the hosting plan's sleep and uptime behavior before relying on it.
