from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_SUM, DELTA, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to compute anomalies
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Calculate overnight gap (log return) to capture mean reversion
    gap = (o - c.shift(1)) / c.shift(1)
    # Compute 20-bar rolling liquidity-adjusted volume trend
    vol_trend = v / TS_MEAN(v, 20)
    # Price momentum using 20-bar windows to improve persistence
    price_mom = (c - c.shift(20)) / c.shift(20)
    # Interaction: Combine gap with volume-adjusted momentum
    # This captures the interaction between overnight sentiment and liquidity flows
    factor = RANK(gap * -1.0) + RANK(price_mom * vol_trend)
    # Return ZSCORE to normalize cross-sectional distribution, ensuring tail-information is preserved
    return ZSCORE(factor)