"""Hyperliquid per-asset precision and leverage validation."""
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP, InvalidOperation


class ExchangeRuleError(ValueError):
    pass


def _positive_decimal(value, field):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ExchangeRuleError(f"{field} must be numeric") from exc
    if not result.is_finite() or result <= 0:
        raise ExchangeRuleError(f"{field} must be finite and positive")
    return result


def market_rule(meta: dict, coin: str) -> dict:
    universe = meta.get("universe") or []
    matches = [item for item in universe if str(item.get("name", "")).upper() == coin.upper()]
    if len(matches) != 1:
        raise ExchangeRuleError(f"Market {coin} missing or ambiguous in Hyperliquid metadata")
    item = matches[0]
    try:
        sz_decimals = int(item["szDecimals"])
        max_leverage = int(item["maxLeverage"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ExchangeRuleError(f"Incomplete market metadata for {coin}") from exc
    if not 0 <= sz_decimals <= 8 or max_leverage <= 0:
        raise ExchangeRuleError(f"Invalid market metadata for {coin}")
    return {"coin": item["name"], "sz_decimals": sz_decimals, "max_leverage": max_leverage}


def quantize_order_values(*, meta: dict, coin: str, size, limit_price, leverage) -> dict:
    rule = market_rule(meta, coin)
    size_value = _positive_decimal(size, "size")
    price_value = _positive_decimal(limit_price, "limit_price")
    leverage_value = _positive_decimal(leverage, "leverage")
    if leverage_value > rule["max_leverage"]:
        raise ExchangeRuleError(
            f"Leverage {leverage_value} exceeds {rule['max_leverage']}x maximum for {coin}"
        )

    size_quantum = Decimal(1).scaleb(-rule["sz_decimals"])
    rounded_size = size_value.quantize(size_quantum, rounding=ROUND_DOWN)
    if rounded_size <= 0:
        raise ExchangeRuleError("Size rounds to zero at the asset's szDecimals")

    # Hyperliquid prices allow at most 5 significant figures and at most
    # (6 - szDecimals) decimal places for perpetual assets.
    significant_places = max(0, 4 - price_value.adjusted())
    decimal_places = min(significant_places, 6 - rule["sz_decimals"])
    price_quantum = Decimal(1).scaleb(-decimal_places)
    rounded_price = price_value.quantize(price_quantum, rounding=ROUND_HALF_UP)
    if rounded_price <= 0:
        raise ExchangeRuleError("Price rounds to zero at the asset's precision")

    return {
        "coin": rule["coin"],
        "size": format(rounded_size, "f"),
        "limit_price": format(rounded_price, "f"),
        "sz_decimals": rule["sz_decimals"],
        "max_leverage": rule["max_leverage"],
    }
