"""Close-based stop loss, take profit and trailing stop for a one-entry v2 candidate."""
from decimal import Decimal

import pandas as pd


def _check_threshold(name, value):
    if value is None:
        return
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be null or a positive integer in basis points")
    if name != "take_profit_bps" and value >= 10_000:
        raise ValueError(f"{name} must be below 10000 bps")


def _signed_move(reference_close, close, side):
    if side not in ("long", "short"):
        raise ValueError("Expected long or short")
    entry, current = (Decimal(str(value)) for value in (reference_close, close))
    if any(not price.is_finite() or price <= 0 for price in (entry, current)):
        raise ValueError("Expected finite positive signal and observed closes")
    return entry, current - entry if side == "long" else entry - current


def stop_loss_hit(reference_close, close, side, loss_bps):
    """Test adverse movement from an entry or trailing reference close."""
    if loss_bps is None:
        return False
    _check_threshold("stop_loss_bps", loss_bps)
    entry, move = _signed_move(reference_close, close, side)
    return -move * 10_000 >= entry * loss_bps


def take_profit_hit(reference_close, close, side, profit_bps):
    """Test favorable movement from the entry signal close."""
    if profit_bps is None:
        return False
    _check_threshold("take_profit_bps", profit_bps)
    entry, move = _signed_move(reference_close, close, side)
    return move * 10_000 >= entry * profit_bps


def generate(bars, symbols, parameters):
    """Emit one complete entry and, on the first leg breach, one flatten request."""
    start, entry_until, exit_until = (pd.Timestamp(parameters[key])
                                      for key in ("entry_at", "entry_valid_until", "exit_valid_until"))
    if any(pd.isna(t) or t.tzinfo is None or t != t.floor("min") for t in (start, entry_until, exit_until)):
        raise ValueError("Expected whole minutes with UTC offsets")
    if not start < entry_until <= exit_until:
        raise ValueError("Expected entry_at < entry_valid_until <= exit_valid_until")
    start, entry_until, exit_until = (stamp.tz_convert(bars.bar_end.dt.tz)
                                      for stamp in (start, entry_until, exit_until))
    weights = parameters["entry_weights"]
    if set(weights) != set(symbols) or not any(weights.values()):
        raise ValueError("Specify entry weights for the complete universe, including at least one leg")
    if any(type(w) not in (int, float) or not -1 <= w <= 1 for w in weights.values()) or sum(map(abs, weights.values())) > 1:
        raise ValueError("Expected finite weights and gross exposure <= 1")
    names = ("stop_loss_bps", "take_profit_bps", "trailing_stop_bps")
    if not any(name in parameters for name in names):
        raise ValueError("Specify an exit threshold, or null to disable it")
    for name in names:
        _check_threshold(name, parameters.get(name))
    loss, profit, trail = (parameters.get(name) for name in names)
    closes = bars.pivot(index="bar_end", columns="symbol", values="close").sort_index()
    if start not in closes.index or closes.loc[start, symbols].isna().any():
        raise ValueError("Expected all entry signal closes at entry_at")
    reference = closes.loc[start]
    rows = [(start, entry_until, symbol, weights[symbol]) for symbol in symbols]
    if any(value is not None for value in (loss, profit, trail)):
        # Expiry is inclusive for fills. A new decision at its own expiry cannot execute.
        observations = closes.loc[(closes.index > start) & (closes.index < exit_until), symbols]
        best = reference.to_dict()
        for when, observed in observations.iterrows():
            exit_hit = False
            for symbol, price in observed.dropna().items():
                if weights[symbol] == 0:
                    continue
                side = "long" if weights[symbol] > 0 else "short"
                if (stop_loss_hit(reference[symbol], price, side, loss)
                        or take_profit_hit(reference[symbol], price, side, profit)
                        or stop_loss_hit(best[symbol], price, side, trail)):
                    exit_hit = True
                    break
                if trail is not None:
                    best[symbol] = (max(best[symbol], price) if side == "long"
                                    else min(best[symbol], price))
            if exit_hit:
                rows.extend((when, exit_until, s, 0.) for s in symbols)
                break
    return pd.DataFrame(rows, columns=["decision_at", "valid_until", "symbol", "weight"])
