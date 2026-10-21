"""Past 6-bar reversal, smoothed over 3 hourly observations."""
def entrypoint(panel):
    price = panel["adj_close"].unstack("secid")
    return -price.pct_change(6, fill_method=None).ewm(span=3, min_periods=3).mean().where(price.notna())
