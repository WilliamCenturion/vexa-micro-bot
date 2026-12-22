"""Pure account-state normalization and duplicate exposure checks."""
def existing_coin_exposure(snapshot: dict) -> set[str]:
    return {str(p.get("coin","")).upper() for p in snapshot.get("positions",[]) if float(p.get("size") or 0)!=0}

def signal_key(signal: dict) -> str:
    return "|".join(str(signal.get(k,"")) for k in ("exchange","symbol","timeframe","candle_timestamp","direction"))

def is_duplicate_signal(signal: dict, known_keys: set[str]) -> bool:
    return signal_key(signal) in known_keys
