"""20-session momentum; NaN means insufficient observed history."""
def entrypoint(panel):
    close = panel["adj_close"].unstack("secid")
    return close / close.shift(20) - 1.0
