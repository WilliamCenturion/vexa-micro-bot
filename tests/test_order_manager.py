import pytest
from execution.order_manager import prepare_limit_order
from core.exchange_rules import ExchangeRuleError

META = {"universe": [{"name": "BTC", "szDecimals": 5, "maxLeverage": 50}]}


def test_prepares_order_using_exchange_precision():
    order = prepare_limit_order(
        meta=META, coin="BTC", is_buy=True, size="0.1234567",
        limit_price="65000.123", leverage=10,
    )
    assert order["coin"] == "BTC"
    assert order["size"] == 0.12345
    assert order["limit_price"] == 65000.0
    assert order["is_buy"] is True


def test_rejects_order_above_exchange_leverage_limit():
    with pytest.raises(ExchangeRuleError):
        prepare_limit_order(
            meta=META, coin="BTC", is_buy=False, size="0.01",
            limit_price="65000", leverage=100,
        )


def test_rejects_invalid_side():
    with pytest.raises(ValueError):
        prepare_limit_order(
            meta=META, coin="BTC", is_buy="buy", size="0.01",
            limit_price="65000", leverage=10,
        )



def test_rejects_order_below_configured_minimum_notional():
    with pytest.raises(ValueError, match="below configured safety floor"):
        prepare_limit_order(
            meta=META, coin="BTC", is_buy=True, size="0.0001",
            limit_price="65000", leverage=10, min_notional_usd=10,
        )


def test_accepts_order_at_or_above_configured_minimum_notional():
    order = prepare_limit_order(
        meta=META, coin="BTC", is_buy=True, size="0.0002",
        limit_price="65000", leverage=10, min_notional_usd=10,
    )
    assert order["notional_usd"] == 13.0
