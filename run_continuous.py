"""Continuous read-only monitor. It prints plans and never sends exchange orders."""
import json
import os
import time
from config import CONFIG
from bot.cycle import MicroBotCycle
from exchange.hyperliquid_info import HyperliquidInfo
from signals.supabase_source import SupabaseSignalSource

POLL_SECONDS=max(10,int(os.getenv("POLL_SECONDS","30")))

def main():
    address=os.getenv("HYPERLIQUID_ACCOUNT_ADDRESS","")
    if not address:
        raise SystemExit("Set HYPERLIQUID_ACCOUNT_ADDRESS in local environment.")
    cycle=MicroBotCycle(
        SupabaseSignalSource(),
        HyperliquidInfo(testnet=CONFIG.testnet),
        address,
        CONFIG,
    )
    print("VEXA Micro Bot read-only monitor started. No orders will be submitted.")
    while True:
        try:
            result=cycle.run_once()
            print(json.dumps(result["decisions"],indent=2,default=str))
        except Exception as exc:
            print(f"cycle_error={type(exc).__name__}: {exc}")
        time.sleep(POLL_SECONDS)

if __name__=="__main__":
    main()
