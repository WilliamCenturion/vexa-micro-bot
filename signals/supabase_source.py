"""Read-only opportunity source. Uses a publishable/read-only key only."""
from __future__ import annotations
import os
import requests

class SupabaseSignalSource:
    def __init__(self,url=None,key=None,timeout=15):
        self.url=(url or os.getenv("SCANNER_SUPABASE_URL","")).rstrip("/")
        self.key=key or os.getenv("SCANNER_SUPABASE_ANON_KEY","")
        self.timeout=timeout
        if not self.url or not self.key:
            raise RuntimeError("SCANNER_SUPABASE_URL and SCANNER_SUPABASE_ANON_KEY are required")

    def latest(self,limit=100):
        headers={"apikey":self.key,"Authorization":f"Bearer {self.key}","Accept":"application/json"}
        params={"select":"id,detected_at,exchange,symbol,direction,timeframe,candle_timestamp,entry,stop_loss,take_profit,signal_score,status",
                "exchange":"ilike.hyperliquid","status":"in.(NEW,ACTIVE)","order":"detected_at.desc","limit":str(limit)}
        response=requests.get(f"{self.url}/rest/v1/opportunities",headers=headers,params=params,timeout=self.timeout)
        response.raise_for_status()
        rows=response.json()
        valid=[]
        for row in rows:
            if str(row.get("direction","")).upper() not in ("LONG","SHORT"):
                continue
            if not all(row.get(k) is not None for k in ("symbol","timeframe","candle_timestamp","entry","stop_loss","take_profit")):
                continue
            valid.append(row)
        return valid
