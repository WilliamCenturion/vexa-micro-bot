"""Run one read-only decision cycle; no order is ever submitted."""
import json
import os
from config import CONFIG
from bot.cycle import MicroBotCycle
from exchange.hyperliquid_info import HyperliquidInfo
from signals.supabase_source import SupabaseSignalSource

def main():
    address=os.getenv("HYPERLIQUID_ACCOUNT_ADDRESS","")
    if not address:
        raise SystemExit("Set HYPERLIQUID_ACCOUNT_ADDRESS in local environment.")
    source=SupabaseSignalSource()
    account=HyperliquidInfo(testnet=CONFIG.testnet)
    cycle=MicroBotCycle(source,account,address,CONFIG)
    result=cycle.run_once()
    print(json.dumps(result,indent=2,default=str))

if __name__=="__main__":
    main()
