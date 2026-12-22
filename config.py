"""Runtime configuration for VEXA Micro Bot."""
from dataclasses import dataclass
import os

@dataclass(frozen=True)
class BotConfig:
    mode: str = os.getenv("BOT_MODE", "paper")
    allowed_symbols: tuple = tuple(x.strip().upper() for x in os.getenv("ALLOWED_SYMBOLS", "VVV,ENA,KPEPE,INIT").split(",") if x.strip())
    target_margin_usd: float = float(os.getenv("TARGET_MARGIN_USD", "2.0"))
    max_concurrent_positions: int = int(os.getenv("MAX_CONCURRENT_POSITIONS", "3"))
    max_total_margin_fraction: float = float(os.getenv("MAX_TOTAL_MARGIN_FRACTION", "0.50"))
    reserve_fraction: float = float(os.getenv("RESERVE_FRACTION", "0.50"))
    target_return_on_margin: float = float(os.getenv("TARGET_RETURN_ON_MARGIN", "0.10"))
    live_trading_enabled: bool = os.getenv("LIVE_TRADING_ENABLED", "false").lower() == "true"
    testnet: bool = os.getenv("HYPERLIQUID_TESTNET", "false").lower() == "true"

CONFIG = BotConfig()
