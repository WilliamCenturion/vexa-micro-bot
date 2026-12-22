"""Hyperliquid adapter factory. Live trading is opt-in and disabled by default."""
from config import CONFIG

class LiveTradingDisabled(RuntimeError):
    pass

def build_exchange():
    if not CONFIG.live_trading_enabled:
        raise LiveTradingDisabled("Set LIVE_TRADING_ENABLED=true only after reviewing safeguards and credentials.")
    try:
        from hyperliquid.exchange import Exchange
        from hyperliquid.utils import constants
        from eth_account import Account
    except ImportError as exc:
        raise RuntimeError("Install the Hyperliquid SDK dependencies first") from exc
    import os
    secret = os.getenv("HYPERLIQUID_PRIVATE_KEY")
    wallet_address = os.getenv("HYPERLIQUID_ACCOUNT_ADDRESS")
    if not secret or not wallet_address:
        raise RuntimeError("Missing Hyperliquid credentials in environment")
    wallet = Account.from_key(secret)
    base_url = constants.TESTNET_API_URL if CONFIG.testnet else constants.MAINNET_API_URL
    return Exchange(wallet, base_url, account_address=wallet_address)
