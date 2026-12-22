"""Continuous decision cycle. Deliberately does not submit orders yet."""
from __future__ import annotations

from core.risk import approve_new_position
from core.position_state import existing_coin_exposure, signal_key
from core.state_store import SQLiteStateStore
from core.persistent_risk import check_persistent_risk
from core.reconciliation import reconcile_account_snapshot
from market_data import fetch_hyperliquid_candles
from strategy.scanner_original import evaluate_signal


class MicroBotCycle:
    def __init__(self, signal_source, account_client, account_address, config,
                 state_store=None):
        self.signal_source = signal_source
        self.account_client = account_client
        self.account_address = account_address
        self.config = config
        self.state_store = state_store or SQLiteStateStore(
            getattr(config, "state_db_path", ":memory:")
        )

    def run_once(self):
        snapshot = self.account_client.account_snapshot(self.account_address)
        reconciliation = reconcile_account_snapshot(snapshot)
        if not reconciliation["safe_to_enter"]:
            return {
                "account": snapshot,
                "reconciliation": reconciliation,
                "decisions": [{
                    "decision": "BLOCK_ALL",
                    "reason": reconciliation["reason"],
                    "unprotected_positions": reconciliation["unprotected_positions"],
                }],
            }

        persistent_risk = check_persistent_risk(
            self.state_store,
            max_daily_loss_usd=float(getattr(self.config, "max_daily_loss_usd", 10.0)),
            max_consecutive_losses=int(getattr(self.config, "max_consecutive_losses", 4)),
        )
        if not persistent_risk.allowed:
            return {
                "account": snapshot,
                "reconciliation": reconciliation,
                "decisions": [{
                    "decision": "BLOCK_ALL",
                    "reason": persistent_risk.reason,
                    "daily_realized_pnl": persistent_risk.daily_realized_pnl,
                    "consecutive_losses": persistent_risk.consecutive_losses,
                }],
            }

        signals = self.signal_source.latest()
        exposed = existing_coin_exposure(snapshot)
        decisions = []
        for signal in signals:
            key = signal_key(signal)
            if self.state_store.is_signal_processed(key):
                continue
            coin = str(signal["symbol"]).strip()
            allowed = {
                str(x).upper() for x in getattr(
                    self.config, "allowed_symbols", ("VVV", "ENA", "KPEPE", "INIT")
                )
            }
            if coin.upper() not in allowed:
                decisions.append({
                    "signal": key, "decision": "SKIP", "coin": coin,
                    "reason": "symbol_not_in_paper_lab_allowlist",
                })
                self.state_store.mark_signal_processed(key)
                continue
            if coin.upper() in exposed:
                decisions.append({
                    "signal": key, "decision": "SKIP",
                    "reason": "coin_already_has_position",
                })
                self.state_store.mark_signal_processed(key)
                continue
            try:
                candles = fetch_hyperliquid_candles(
                    coin=coin, timeframe=signal["timeframe"],
                    start_ms=int(signal["candle_timestamp"]), limit=500,
                    testnet=self.config.testnet,
                )
                evaluation = evaluate_signal(signal, candles)
            except Exception as exc:
                decisions.append({
                    "signal": key, "decision": "DATA_ERROR", "coin": coin,
                    "timeframe": str(signal.get("timeframe")),
                    "reason": f"{type(exc).__name__}: {exc}",
                })
                continue
            if evaluation.status != "PENDING":
                decisions.append({
                    "signal": key, "decision": "SKIP",
                    "reason": f"entry_{evaluation.status.lower()}:{evaluation.reason}",
                })
                self.state_store.mark_signal_processed(key)
                continue
            risk = approve_new_position(
                available_balance_usd=float(snapshot["withdrawable_usd"]),
                open_margin_usd=float(snapshot["used_margin_usd"]),
                open_positions=len(snapshot["positions"]),
                open_orders_count=len(snapshot.get("open_orders", [])),
                target_margin_usd=self.config.target_margin_usd,
                leverage=10.0,
                max_positions=self.config.max_concurrent_positions,
                max_total_margin_fraction=self.config.max_total_margin_fraction,
                reserve_fraction=self.config.reserve_fraction,
            )
            if not risk.allowed:
                decisions.append({
                    "signal": key, "decision": "BLOCK", "reason": risk.reason,
                })
                continue
            decisions.append({
                "signal": key, "decision": "READY_FOR_EXECUTION_REVIEW",
                "coin": coin, "direction": str(signal["direction"]).upper(),
                "entry": float(signal["entry"]), "stop_loss": float(signal["stop_loss"]),
                "take_profit": float(signal["take_profit"]),
                "margin_usd": risk.allocation.margin_usd,
                "notional_usd": risk.allocation.notional_usd,
                "leverage": risk.allocation.leverage,
                "reason": "entry_level_not_yet_touched_in_closed_candles",
            })
            self.state_store.mark_signal_processed(key)
        return {
            "account": snapshot,
            "reconciliation": reconciliation,
            "decisions": decisions,
        }
