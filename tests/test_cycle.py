from types import SimpleNamespace
from bot.cycle import MicroBotCycle

class Source:
    def latest(self):
        return [{"id":"1","exchange":"hyperliquid","symbol":"BTC","timeframe":"15m",
          "candle_timestamp":1000,"direction":"LONG","entry":100,"stop_loss":95,
          "take_profit":110}]
class Account:
    def account_snapshot(self,address):
        return {"withdrawable_usd":9,"used_margin_usd":0,"positions":[],"open_orders":[]}
def test_cycle_never_submits_and_returns_review_plan(monkeypatch, tmp_path):
    import bot.cycle as module
    import pandas as pd
    monkeypatch.setattr(module,"fetch_hyperliquid_candles",lambda **kwargs: pd.DataFrame(
        [{"timestamp":1900,"open":101,"high":102,"low":100.5,"close":101}],
    ))
    cfg=SimpleNamespace(allowed_symbols=("BTC",),testnet=False,target_margin_usd=2,max_concurrent_positions=3,
        max_total_margin_fraction=.5,reserve_fraction=.5,
        state_db_path=str(tmp_path / "cycle-review.sqlite3"))
    cycle=MicroBotCycle(Source(),Account(),"0xabc",cfg)
    result=cycle.run_once()
    assert result["decisions"][0]["decision"]=="READY_FOR_EXECUTION_REVIEW"
    assert result["decisions"][0]["margin_usd"]==2


def test_cycle_does_not_process_same_signal_twice(monkeypatch, tmp_path):
    import bot.cycle as module
    import pandas as pd
    monkeypatch.setattr(module, "fetch_hyperliquid_candles", lambda **kwargs: pd.DataFrame(
        [{"timestamp": 1900, "open": 101, "high": 102, "low": 100.5, "close": 101}],
    ))
    cfg = SimpleNamespace(
        allowed_symbols=("BTC",), testnet=False, target_margin_usd=2,
        max_concurrent_positions=3, max_total_margin_fraction=.5, reserve_fraction=.5,
        state_db_path=str(tmp_path / "cycle-idempotency.sqlite3"),
    )
    cycle = MicroBotCycle(Source(), Account(), "0xabc", cfg)
    first = cycle.run_once()
    second = cycle.run_once()
    assert first["decisions"][0]["decision"] == "READY_FOR_EXECUTION_REVIEW"
    assert second["decisions"] == []


def test_cycle_blocks_when_persistent_kill_switch_is_enabled(monkeypatch, tmp_path):
    import bot.cycle as module
    from core.state_store import SQLiteStateStore
    store = SQLiteStateStore(str(tmp_path / "cycle-state.sqlite3"))
    store.set_kill_switch(True)
    cfg = SimpleNamespace(
        allowed_symbols=("BTC",), testnet=False, target_margin_usd=2,
        max_concurrent_positions=3, max_total_margin_fraction=.5, reserve_fraction=.5,
        max_daily_loss_usd=10, max_consecutive_losses=4,
    )
    cycle = MicroBotCycle(Source(), Account(), "0xabc", cfg, state_store=store)
    result = cycle.run_once()
    assert result["decisions"][0]["decision"] == "BLOCK_ALL"
    assert result["decisions"][0]["reason"] == "manual_kill_switch"
