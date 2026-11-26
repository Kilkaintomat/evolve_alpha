"""Long/flat SBER targets on changes of the fast/slow EWMA regime."""
import pandas as pd


def generate(bars, symbols, parameters):
    if symbols != ["SBER"]:
        raise ValueError("SBER EWMA requires the single SBER instrument")
    fast, slow, size, minutes = (parameters[k] for k in
                                 ("fast_span", "slow_span", "entry_shares", "valid_minutes"))
    if (any(type(v) is not int or v <= 0 for v in (fast, slow, size, minutes)) or fast >= slow):
        raise ValueError("Expected positive integer spans, shares and validity with fast_span < slow_span")
    prices = bars.set_index("bar_end").close.sort_index()
    fast_mean = prices.ewm(span=fast, adjust=False, min_periods=fast).mean()
    slow_mean = prices.ewm(span=slow, adjust=False, min_periods=slow).mean()
    targets = fast_mean.gt(slow_mean).astype("int64") * size
    changes = targets[targets.ne(targets.shift(fill_value=0))]
    return pd.DataFrame({
        "decision_id": pd.array(["sber-" + t.isoformat() for t in changes.index], dtype="string"),
        "decision_at": changes.index, "valid_until": changes.index + pd.Timedelta(minutes=minutes),
        "symbol": pd.array(["SBER"] * len(changes), dtype="string"), "target_shares": changes.to_numpy(),
    })
