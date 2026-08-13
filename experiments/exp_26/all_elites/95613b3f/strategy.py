from __future__ import annotations
import pandas as pd
from helper import RSQUARE_T, ZSCORE, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract key inputs as wide frames (begin x secid)
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Trend Quality: Capture the linearity of the price trend using R-squared
    # Use 30 days to capture intermediate momentum while staying responsive
    trend_q = RSQUARE_T(close, 30)

    # 2. Volume Anomaly: Abnormal volume (current vol / 60-day average)
    # Identifies liquidity-supported conviction in the price action
    avg_vol = TS_MEAN(vol, 60)
    vol_anomaly = vol / (avg_vol + 1e-9)

    # 3. Combine: Liquidity-weighted trend strength
    raw_signal = trend_q * vol_anomaly

    # 4. Beta-Neutralization: Remove market beta to improve B2 performance
    # Calculating beta on a 30-day window to match the trend horizon
    beta = REGBETA(ret, mkt, 30)
    neutral_signal = raw_signal - (beta * mkt)

    # 5. Cross-sectional Scaling: Normalize for stable ranking and neutral book projection
    # ZSCORE reduces impact of cross-sectional outliers across the 50-stock universe
    return ZSCORE(neutral_signal)