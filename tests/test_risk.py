from core.risk import approve_new_position


def test_allows_small_position_and_preserves_capacity():
    d = approve_new_position(available_balance_usd=9, open_margin_usd=0, open_positions=0)
    assert d.allowed and d.allocation.margin_usd == 2


def test_blocks_at_position_limit():
    d = approve_new_position(available_balance_usd=9, open_margin_usd=1, open_positions=3)
    assert not d.allowed and d.reason == "max_concurrent_positions"


def test_blocks_when_portfolio_cap_is_used():
    d = approve_new_position(available_balance_usd=4, open_margin_usd=5, open_positions=1)
    assert not d.allowed and d.reason == "portfolio_margin_cap"


def test_reduces_margin_to_remaining_cap():
    d = approve_new_position(available_balance_usd=9, open_margin_usd=6, open_positions=1)
    assert d.allowed and d.allocation.margin_usd == 1.5


def test_blocks_new_entry_when_any_open_order_needs_reconciliation():
    d = approve_new_position(
        available_balance_usd=9, open_margin_usd=0, open_positions=0,
        open_orders_count=1,
    )
    assert not d.allowed
    assert d.reason == "open_orders_present_reconcile_before_new_entry"


def test_rejects_non_finite_risk_inputs():
    import pytest
    with pytest.raises(ValueError):
        approve_new_position(
            available_balance_usd=float("nan"), open_margin_usd=0, open_positions=0
        )
