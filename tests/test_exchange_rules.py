import pytest
from core.exchange_rules import ExchangeRuleError, market_rule, quantize_order_values

META = {"universe": [
    {"name": "BTC", "szDecimals": 5, "maxLeverage": 50},
    {"name": "ETH", "szDecimals": 4, "maxLeverage": 25},
]}


def test_market_rule_reads_asset_specific_metadata():
    assert market_rule(META, "btc") == {
        "coin": "BTC", "sz_decimals": 5, "max_leverage": 50
    }


def test_size_is_rounded_down_to_asset_precision():
    result = quantize_order_values(
        meta=META, coin="BTC", size="0.1234567", limit_price="65000.123",
        leverage=10,
    )
    assert result["size"] == "0.12345"


def test_price_respects_five_significant_figures_and_decimal_limit():
    result = quantize_order_values(
        meta=META, coin="BTC", size="0.01", limit_price="65000.123",
        leverage=10,
    )
    assert result["limit_price"] == "65000"


def test_rejects_leverage_above_asset_limit():
    with pytest.raises(ExchangeRuleError):
        quantize_order_values(
            meta=META, coin="ETH", size="0.1", limit_price="3000", leverage=30
        )


def test_rejects_unknown_asset_and_zero_after_rounding():
    with pytest.raises(ExchangeRuleError):
        market_rule(META, "VVV")
    with pytest.raises(ExchangeRuleError):
        quantize_order_values(
            meta=META, coin="BTC", size="0.000001", limit_price="65000", leverage=5
        )
