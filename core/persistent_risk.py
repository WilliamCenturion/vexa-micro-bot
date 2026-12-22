"""Persistent risk-stop checks, independent of order execution."""
from dataclasses import dataclass


@dataclass(frozen=True)
class PersistentRiskStatus:
    allowed: bool
    reason: str
    daily_realized_pnl: float
    consecutive_losses: int


def check_persistent_risk(store, *, max_daily_loss_usd: float,
                          max_consecutive_losses: int) -> PersistentRiskStatus:
    if max_daily_loss_usd <= 0 or max_consecutive_losses <= 0:
        raise ValueError("Risk-stop limits must be positive")
    pnl = float(store.daily_realized_pnl())
    losses = int(store.consecutive_losses())
    if store.kill_switch_enabled():
        return PersistentRiskStatus(False, "manual_kill_switch", pnl, losses)
    if pnl <= -abs(max_daily_loss_usd):
        return PersistentRiskStatus(False, "max_daily_loss_reached", pnl, losses)
    if losses >= max_consecutive_losses:
        return PersistentRiskStatus(False, "max_consecutive_losses_reached", pnl, losses)
    return PersistentRiskStatus(True, "risk_limits_ok", pnl, losses)
