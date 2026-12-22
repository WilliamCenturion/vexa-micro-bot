"""Public Hyperliquid candle data; this module has no order capability."""
from __future__ import annotations
import time
import requests
import pandas as pd

INFO_URL = "https://api.hyperliquid.xyz/info"
INTERVAL_MS = {"5m":300_000,"15m":900_000,"1h":3_600_000,"4h":14_400_000,"1d":86_400_000}

def fetch_hyperliquid_candles(coin: str, timeframe: str, start_ms: int,
                              limit: int = 500) -> pd.DataFrame:
    if timeframe not in INTERVAL_MS:
        raise ValueError(f"Unsupported timeframe: {timeframe}")
    if not coin or start_ms < 0 or limit < 1:
        raise ValueError("Invalid candle request")
    end_ms = min(int(time.time()*1000), int(start_ms)+limit*INTERVAL_MS[timeframe])
    response = requests.post(INFO_URL, json={"type":"candleSnapshot","req":{
        "coin":coin,"interval":timeframe,"startTime":int(start_ms),"endTime":end_ms
    }}, timeout=25)
    response.raise_for_status()
    rows = response.json()
    frame = pd.DataFrame([{"timestamp":int(x["t"]),"open":float(x["o"]),
        "high":float(x["h"]),"low":float(x["l"]),"close":float(x["c"]),
        "volume":float(x["v"])} for x in rows])
    if frame.empty:
        return frame
    frame = frame.drop_duplicates("timestamp").sort_values("timestamp").reset_index(drop=True)
    current_open = (int(time.time()*1000)//INTERVAL_MS[timeframe])*INTERVAL_MS[timeframe]
    return frame[frame.timestamp < current_open].copy()
