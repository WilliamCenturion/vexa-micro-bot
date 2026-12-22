from core.reconciliation import reconcile_account_snapshot


def test_flat_account_without_orders_is_safe_to_enter():
    result = reconcile_account_snapshot({"positions": [], "open_orders": []})
    assert result["safe_to_enter"] is True
    assert result["state"] == "RECONCILED"


def test_open_entry_order_blocks_new_entry():
    result = reconcile_account_snapshot({
        "positions": [],
        "open_orders": [{"coin": "VVV", "oid": 10, "side": "B", "orderType": "Limit"}],
    })
    assert result["safe_to_enter"] is False
    assert result["reason"] == "open_orders_require_reconciliation"


def test_position_without_stop_and_take_profit_is_unprotected():
    result = reconcile_account_snapshot({
        "positions": [{"coin": "VVV", "size": 100}],
        "open_orders": [],
    })
    assert result["safe_to_enter"] is False
    assert result["unprotected_positions"][0]["missing"] == ["sl", "tp"]


def test_position_requires_both_reduce_only_stop_and_take_profit():
    result = reconcile_account_snapshot({
        "positions": [{"coin": "VVV", "size": 100}],
        "open_orders": [
            {"coin": "VVV", "oid": 1, "side": "A", "reduceOnly": True, "orderType": "Stop Market"},
            {"coin": "VVV", "oid": 2, "side": "A", "reduceOnly": True, "orderType": "Take Profit Market"},
        ],
    })
    assert result["safe_to_enter"] is False  # existing protective orders still require reconciliation
    assert result["unprotected_positions"] == []


def test_wrong_side_and_non_reduce_only_orders_do_not_protect():
    result = reconcile_account_snapshot({
        "positions": [{"coin": "VVV", "size": -100}],
        "open_orders": [
            {"coin": "VVV", "oid": 1, "side": "A", "reduceOnly": True, "orderType": "Stop Market"},
            {"coin": "VVV", "oid": 2, "side": "B", "reduceOnly": False, "orderType": "Take Profit Market"},
        ],
    })
    assert result["unprotected_positions"][0]["missing"] == ["sl", "tp"]
