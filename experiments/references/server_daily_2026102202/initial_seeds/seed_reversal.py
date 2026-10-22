"""Smoothed short-term reversal based only on past returns."""
def entrypoint(panel):
    returns = panel["ret"].unstack("secid")
    return -returns.rolling(5, min_periods=5).sum().rolling(10, min_periods=10).mean()
