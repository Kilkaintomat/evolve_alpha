from helper import SHIFT

def entrypoint(panel):
    close = panel["close"].unstack("secid")
    return SHIFT(close, 5) / close
