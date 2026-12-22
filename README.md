# VEXA Micro Bot

Independent Hyperliquid microtrading bot project. The VEXA Scanner and Paper Lab are not modified.

## Design goals
- Continuously monitor markets and strategy opportunities.
- Support LONG and SHORT signals and multiple positions subject to portfolio limits.
- Use runtime account balance; never hardcode the user's current balance.
- Use an indicative target margin around USD 2 per order, dynamically reduced when free collateral or risk limits require it.
- Target a gross return on margin as a strategy parameter; report net PnL after fees, funding and slippage.
- Include dynamic exits, protective stops, duplicate-order prevention and portfolio-level risk controls.

## Live integration status
The Hyperliquid SDK adapter and guarded order entry point are scaffolded. Live order submission is disabled by default. Validate on testnet, including account reconciliation, sizing, precision, protective orders and emergency shutdown, before considering mainnet. Never commit `.env`, private keys or wallet seed phrases.

## Setup
1. `python -m venv .venv`
2. Activate the environment.
3. `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and keep credentials local.
5. Run `pytest`.

This is not yet a complete autonomous trading system. Market scanner, strategy parity with Paper Lab, account reconciliation, dynamic exit orchestration and end-to-end tests remain to be implemented.
