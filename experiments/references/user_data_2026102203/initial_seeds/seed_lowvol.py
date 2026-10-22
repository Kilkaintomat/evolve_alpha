"""Rank less volatile securities higher."""
def entrypoint(panel):
    returns = panel["ret"].unstack("secid")
    return -returns.rolling(40, min_periods=30).std()
