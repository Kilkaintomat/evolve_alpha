def entrypoint(panel):
    close = panel["close"].unstack("secid")
    open = panel["open"].unstack("secid")
    return (close - open) / open
