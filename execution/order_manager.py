"""Validated Hyperliquid order preparation and guarded submission."""
from core.exchange_rules import quantize_order_values
from exchange.hyperliquid_client import build_exchange
from exchange.hyperliquid_info import HyperliquidInfo
from config import CONFIG


def prepare_limit_order(*, meta: dict, coin: str, is_buy: bool, size,
                        limit_price, leverage: float, reduce_only: bool = False,
                        min_notional_usd: float = 10.0) -> dict:
    if not isinstance(is_buy, bool):
        raise ValueError("is_buy must be a boolean")
    if not isinstance(min_notional_usd, (int, float)) or min_notional_usd <= 0:
        raise ValueError("min_notional_usd must be positive")
    normalized = quantize_order_values(
        meta=meta, coin=coin, size=size, limit_price=limit_price, leverage=leverage
    )
    notional = float(normalized["size"]) * float(normalized["limit_price"])
    if notional < float(min_notional_usd):
        raise ValueError(
            f"Order notional ${notional:.8f} is below configured safety floor "
            f"${float(min_notional_usd):.2f}"
        )
    return {
        "coin": normalized["coin"],
        "is_buy": is_buy,
        "size": float(normalized["size"]),
        "limit_price": float(normalized["limit_price"]),
        "reduce_only": bool(reduce_only),
        "leverage": float(leverage),
        "notional_usd": notional,
    }


def submit_limit_order(*, coin: str, is_buy: bool, size: float, limit_price: float,
                       leverage: float, reduce_only: bool = False,
                       min_notional_usd: float = 10.0):
    """Submit only after runtime metadata validation and explicit live enablement."""
    metadata = HyperliquidInfo(testnet=CONFIG.testnet).meta()
    order = prepare_limit_order(
        meta=metadata, coin=coin, is_buy=is_buy, size=size,
        limit_price=limit_price, leverage=leverage, reduce_only=reduce_only,
        min_notional_usd=min_notional_usd,
    )
    exchange = build_exchange()  # remains disabled unless explicitly enabled in config
    return exchange.order(
        order["coin"], order["is_buy"], order["size"], order["limit_price"],
        {"limit": {"tif": "Gtc"}}, reduce_only=order["reduce_only"],
    )
