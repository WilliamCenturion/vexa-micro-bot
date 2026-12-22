from core.sizing import calculate_allocation

def test_two_dollar_target_with_nine_available():
    a = calculate_allocation(9, 2, 10)
    assert a.margin_usd == 2
    assert a.notional_usd == 20

def test_dynamic_margin_when_balance_is_low():
    a = calculate_allocation(3, 2, 10)
    assert a.margin_usd == 1.5

def test_no_allocation_without_balance():
    assert calculate_allocation(0) is None
