"""Read-only Hyperliquid account and market metadata client."""
from __future__ import annotations
import requests

MAINNET_INFO="https://api.hyperliquid.xyz/info"
TESTNET_INFO="https://api.hyperliquid-testnet.xyz/info"

class HyperliquidInfo:
    def __init__(self, testnet: bool=True, timeout: int=15):
        self.url=TESTNET_INFO if testnet else MAINNET_INFO
        self.timeout=timeout

    def _post(self,payload):
        response=requests.post(self.url,json=payload,timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def account_state(self,address: str) -> dict:
        if not address:
            raise ValueError("Account address is required")
        return self._post({"type":"clearinghouseState","user":address})

    def open_orders(self,address: str) -> list:
        if not address:
            raise ValueError("Account address is required")
        return self._post({"type":"openOrders","user":address})

    def meta(self) -> dict:
        return self._post({"type":"meta"})

    def mids(self) -> dict:
        return self._post({"type":"allMids"})

    def account_snapshot(self,address: str) -> dict:
        state=self.account_state(address)
        summary=state.get("marginSummary") or state.get("crossMarginSummary") or {}
        positions=[]
        used_margin=0.0
        for item in state.get("assetPositions",[]):
            p=item.get("position") or {}
            size=float(p.get("szi") or 0)
            if size == 0:
                continue
            margin=float(p.get("marginUsed") or 0)
            used_margin += margin
            positions.append({
                "coin":p.get("coin"),"size":size,"entry_price":float(p.get("entryPx") or 0),
                "margin_used":margin,"unrealized_pnl":float(p.get("unrealizedPnl") or 0),
                "leverage":(p.get("leverage") or {}).get("value")
            })
        return {
            "account_value_usd":float(summary.get("accountValue") or 0),
            "withdrawable_usd":float(state.get("withdrawable") or 0),
            "used_margin_usd":used_margin,
            "positions":positions,
            "open_orders":self.open_orders(address),
        }
