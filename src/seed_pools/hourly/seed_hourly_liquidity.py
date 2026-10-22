"""Intrabar reversal conditioned on observed turnover."""
def entrypoint(panel):
    close = panel["close"].unstack("secid")
    opening = panel["open"].unstack("secid")
    value = panel["value"].unstack("secid")
    activity = value.div(value.rolling(20, min_periods=10).mean()).clip(0, 5)
    return -(close / opening - 1) * activity
