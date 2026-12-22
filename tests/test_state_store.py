import pytest
from core.state_store import SQLiteStateStore
from core.persistent_risk import check_persistent_risk


def test_signal_idempotency_survives_store_reopen(tmp_path):
    path = str(tmp_path / "state.sqlite3")
    first = SQLiteStateStore(path)
    assert not first.is_signal_processed("signal-1")
    first.mark_signal_processed("signal-1")
    second = SQLiteStateStore(path)
    assert second.is_signal_processed("signal-1")


def test_kill_switch_persists(tmp_path):
    store = SQLiteStateStore(str(tmp_path / "state.sqlite3"))
    store.set_kill_switch(True)
    status = check_persistent_risk(
        store, max_daily_loss_usd=10, max_consecutive_losses=3
    )
    assert not status.allowed
    assert status.reason == "manual_kill_switch"


def test_daily_loss_limit_blocks(tmp_path):
    store = SQLiteStateStore(str(tmp_path / "state.sqlite3"))
    store.record_closed_trade(-4)
    store.record_closed_trade(-6)
    status = check_persistent_risk(
        store, max_daily_loss_usd=10, max_consecutive_losses=5
    )
    assert not status.allowed
    assert status.reason == "max_daily_loss_reached"


def test_consecutive_loss_limit_blocks(tmp_path):
    store = SQLiteStateStore(str(tmp_path / "state.sqlite3"))
    store.record_closed_trade(-1)
    store.record_closed_trade(-2)
    status = check_persistent_risk(
        store, max_daily_loss_usd=100, max_consecutive_losses=2
    )
    assert not status.allowed
    assert status.reason == "max_consecutive_losses_reached"


def test_winning_trade_resets_consecutive_loss_count(tmp_path):
    store = SQLiteStateStore(str(tmp_path / "state.sqlite3"))
    store.record_closed_trade(-1)
    store.record_closed_trade(0.5)
    assert store.consecutive_losses() == 0


def test_rejects_non_positive_limits(tmp_path):
    store = SQLiteStateStore(str(tmp_path / "state.sqlite3"))
    with pytest.raises(ValueError):
        check_persistent_risk(store, max_daily_loss_usd=0, max_consecutive_losses=3)
