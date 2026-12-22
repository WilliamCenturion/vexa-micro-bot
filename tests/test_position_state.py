from core.position_state import existing_coin_exposure,signal_key,is_duplicate_signal

def test_open_coin_exposure():
    s={"positions":[{"coin":"BTC","size":0.1},{"coin":"ETH","size":0}]}
    assert existing_coin_exposure(s)=={"BTC"}

def test_signal_key_is_stable_and_duplicate_checked():
    row={"exchange":"hyperliquid","symbol":"BTC","timeframe":"15m","candle_timestamp":123,"direction":"LONG"}
    key=signal_key(row)
    assert is_duplicate_signal(row,{key})
    assert not is_duplicate_signal(row,set())
