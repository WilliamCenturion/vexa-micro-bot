"""Public Hyperliquid candle data; this module has no order capability."""
from __future__ import annotations
import time
import requests
import pandas as pd

MAINNET_INFO = "https://api.hyperliquid.xyz/info"
TESTNET_INFO = "https://api.hyperliquid-testnet.xyz/info"
INTERVAL_MS = {"5m": 300_000, "15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}

def fetch_hyperliquid_candles(coin: str, timeframe: str, start_ms: int,
                              limit: int = 500, testnet: bool = False) -> pd.DataFrame:
    if timeframe not in INTERVAL_MS:
        raise ValueError(f"Unsupported timeframe: {timeframe}")
    if not coin or start_ms < 0 or limit < 1:
        raise ValueError("Invalid candle request")
    end_ms = min(int(time.time() * 1000), int(start_ms) + limit * INTERVAL_MS[timeframe])
    url = TESTNET_INFO if testnet else MAINNET_INFO
    payload = {"type": "candleSnapshot", "req": {
        "coin": coin, "interval": timeframe, "startTime": int(start_ms), "endTime": end_ms
    }}
    last_error = None
    for attempt in range(3):
        try:
            response = requests.post(url, json=payload, timeout=25)
            if not response.ok:
                detail = response.text[:400].replace("\\n", " ")
                raise requests.HTTPError(
                    f"candleSnapshot {coin} {timeframe}: HTTP {response.status_code}: {detail}",
                    response=response,
                )
            rows = response.json()
            break
        except (requests.Timeout, requests.ConnectionError, requests.HTTPError) as exc:
            last_error = exc
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if status is not None and 400 <= status < 500 and status != 429:
                raise
            if attempt < 2:
                time.sleep(1.5 * (2 ** attempt))
    else:
        raise RuntimeError(f"Hyperliquid candle request failed for {coin} {timeframe}: {last_error}") from last_error
    frame = pd.DataFrame([{
        "timestamp": int(x["t"]), "open": float(x["o"]), "high": float(x["h"]),
        "low": float(x["l"]), "close": float(x["c"]), "volume": float(x["v"]),
    } for x in rows])
    if frame.empty:
        return frame
    frame = frame.drop_duplicates("timestamp").sort_values("timestamp").reset_index(drop=True)
    current_open = (int(time.time() * 1000) // INTERVAL_MS[timeframe]) * INTERVAL_MS[timeframe]
    return frame[frame.timestamp < current_open].copy()
