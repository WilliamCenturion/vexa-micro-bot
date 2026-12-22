"""Conservative read-only reconciliation of Hyperliquid positions and protective orders.

This module never submits or cancels orders. Unknown or ambiguous exchange state
is treated as unprotected and blocks new entries.
"""
from __future__ import annotations


def _is_trigger_order(order: dict) -> bool:
    order_type = str(order.get("orderType") or order.get("order_type") or "").lower()
    return "stop" in order_type or "take profit" in order_type or "trigger" in order_type


def reconcile_account_snapshot(snapshot: dict) -> dict:
    if not isinstance(snapshot, dict):
        raise ValueError("snapshot must be a dictionary")
    positions = snapshot.get("positions")
    orders = snapshot.get("open_orders")
    if not isinstance(positions, list) or not isinstance(orders, list):
        return {
            "safe_to_enter": False,
            "state": "UNKNOWN",
            "reason": "account_snapshot_missing_positions_or_open_orders",
            "unprotected_positions": [],
            "protective_orders": [],
        }

    active = [
        p for p in positions
        if isinstance(p, dict) and _nonzero(p.get("size"))
    ]
    protective = [
        o for o in orders
        if isinstance(o, dict) and bool(o.get("reduceOnly", o.get("reduce_only", False)))
        and _is_trigger_order(o)
    ]

    unprotected = []
    for position in active:
        coin = str(position.get("coin") or "").upper()
        size = float(position.get("size") or 0)
        side = "LONG" if size > 0 else "SHORT"
        matching = [
            order for order in protective
            if str(order.get("coin") or "").upper() == coin
            and _order_reduces_position(order, side)
        ]
        kinds = {_protective_kind(order) for order in matching}
        if not {"sl", "tp"}.issubset(kinds):
            unprotected.append({"coin": coin, "side": side, "missing": sorted({"sl", "tp"} - kinds)})

    return {
        "safe_to_enter": len(orders) == 0 and len(unprotected) == 0,
        "state": "RECONCILED" if not unprotected else "UNPROTECTED_POSITION",
        "reason": "no_open_orders_or_unprotected_positions" if not orders and not unprotected
                  else "open_orders_require_reconciliation" if orders
                  else "position_missing_stop_or_take_profit",
        "unprotected_positions": unprotected,
        "protective_orders": [str(o.get("oid", "")) for o in protective],
    }


def _nonzero(value) -> bool:
    try:
        number = float(value or 0)
        return number != 0 and number == number and abs(number) != float("inf")
    except (TypeError, ValueError):
        return False


def _protective_kind(order: dict) -> str:
    value = str(order.get("orderType") or order.get("order_type") or "").lower()
    if "stop" in value:
        return "sl"
    if "take profit" in value or "takeprofit" in value:
        return "tp"
    return "unknown"


def _order_reduces_position(order: dict, side: str) -> bool:
    order_side = str(order.get("side") or "").upper()
    # Hyperliquid uses B for buy and A for ask/sell.
    if side == "LONG":
        return order_side in ("A", "SELL")
    return order_side in ("B", "BUY")
