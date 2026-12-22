import pandas as pd
from strategy.scanner_original import evaluate_signal

def sig(direction="LONG"):
    return {"entry":100,"stop_loss":95 if direction=="LONG" else 105,
            "take_profit":110 if direction=="LONG" else 90,
            "direction":direction,"candle_timestamp":1000}

def frame(rows):
    return pd.DataFrame(rows,columns=["timestamp","open","high","low","close"])

def test_signal_candle_is_excluded_and_target_closes():
    r=evaluate_signal(sig(),frame([(1000,100,111,99,108),(1300,100,111,99,109)]))
    assert r.status=="CLOSED" and r.reason=="TAKE_PROFIT" and r.exit_price==110

def test_same_candle_stop_and_target_is_conservative():
    r=evaluate_signal(sig(),frame([(1300,100,111,94,101)]))
    assert r.reason=="STOP_AMBIGUOUS_CONSERVATIVE" and r.exit_price==95

def test_short_stop():
    r=evaluate_signal(sig("SHORT"),frame([(1300,100,106,99,104)]))
    assert r.status=="CLOSED" and r.reason=="STOP"

def test_no_entry_touch_is_pending():
    # LONG entry is 100; this candle stays entirely above the entry.
    r=evaluate_signal(sig(),frame([(1300,102,104,101,102)]))
    assert r.status=="PENDING"

def test_invalid_levels_rejected():
    s=sig(); s["take_profit"]=94
    assert evaluate_signal(s,frame([(1300,100,111,90,100)])).status=="INVALID"
