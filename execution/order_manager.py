"""Guarded order submission entry point. Never call without risk validation."""
from exchange.hyperliquid_client import build_exchange

def submit_limit_order(*, coin: str, is_buy: bool, size: float, limit_price: float,
                       reduce_only: bool = False):
    if size <= 0 or limit_price <= 0:
        raise ValueError("Order size and price must be positive")
    exchange = build_exchange()  # refuses unless live trading is explicitly enabled
    return exchange.order(coin, is_buy, size, limit_price,
                          {"limit": {"tif": "Gtc"}}, reduce_only=reduce_only)
