"""48-bar momentum excluding the most recent 3 bars."""
def entrypoint(panel):
    price = panel["adj_close"].unstack("secid")
    return price.shift(3).div(price.shift(48)).sub(1).where(price.notna())
