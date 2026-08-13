from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format; use adj_close for returns and vwap for microstructure
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    tv = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Pressure: capture deviation from VWAP
    # Normalize by price to get percentage-based deviation
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Intraday Conviction Gate: normalize by 20-day rolling volatility
    # TS_STD provides a smoother volatility measure than daily range (h-l)
    vol_norm = TS_STD(ret, 20)
    vol_norm_pressure = pressure / (vol_norm + 1e-9)

    # 3. Liquidity Exhaustion Mechanism
    # Use raw abnormal volume instead of ranked turnover to isolate genuine liquidity shocks
    avg_vol = TS_MEAN(tv, 20)
    abn_vol = tv / (avg_vol + 1e-9)
    raw_signal = vol_norm_pressure * abn_vol

    # 4. Temporal Smoothing
    # Increased decay window to 60 to stabilize the signal and reduce turnover regularizer penalty
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 5. Market Regime Alignment
    # Align signal with the sign of the 20-day IMOEX trend to bias towards market direction
    mkt_trend = TS_MEAN(mkt_ret, 20)
    regime_aligned = smoothed * (mkt_trend > 0).astype(int).replace(0, -1)

    # 6. Final Cross-Sectional Ranking
    # ZSCORE keeps the distribution stable for rank-based selection
    return ZSCORE(regime_aligned)