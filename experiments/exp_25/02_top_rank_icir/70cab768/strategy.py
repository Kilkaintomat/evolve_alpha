from __future__ import annotations
import pandas as pd
from helper import RANK, CORR, DECAYLINEAR, ZSCORE, TS_STD, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations;
    # using adj_close for return calculations to handle distributions
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic Momentum:
    # Regress returns on market returns to extract the residual component.
    # This forces the factor to identify stocks with specific internal momentum.
    beta = REGBETA(ret, mkt, 126)
    res_ret = ret - (beta.shift(1) * mkt)
    mom = res_ret.rolling(90).sum()

    # 2. Abnormal Turnover:
    # Use turnover relative to its own recent history to identify transient liquidity shocks.
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 3. Microstructure Divergence:
    # Price deviation from VWAP provides a measure of intra-day liquidity pressure.
    # Interaction with abnormal volume filters for high-conviction entries.
    pressure = (c - vwap) / (c + 1e-9)
    raw_signal = (RANK(mom) * 0.5) + (RANK(pressure) * 0.5) * ZSCORE(abnormal_vol)

    # 4. Persistence Enforcement:
    # Increase decay window to 120 bars to aggressively dampen turnover and prioritize long-term trends.
    # This reduces signal churn to align with target turnover metrics.
    smoothed = DECAYLINEAR(raw_signal, 120)

    return RANK(smoothed)