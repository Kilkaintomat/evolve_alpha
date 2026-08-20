from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data
    c = panel['adj_close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure friction: Price vs VWAP divergence
    # Divergence from VWAP helps identify stocks trading away from liquidity-neutral price
    divergence = (c / v - 1)

    # 2. Abnormal volume: detect information influx
    # Normalized volume ratio captures trading conviction
    vol_avg = vol.rolling(60).mean()
    vol_norm = vol / (vol_avg + 1e-8)

    # 3. Combine initial signal with volume intensity
    raw_signal = divergence * vol_norm

    # 4. Beta-neutralize to isolate idiosyncratic alpha
    # 252-day trailing beta removes systemic market risk
    beta = REGBETA(ret, mkt, 252)
    neutralized = raw_signal - (beta.shift(1) * mkt)

    # 5. Smooth the signal to reduce turnover
    # EMA with span=20 provides a low-pass filter for the signal path
    smoothed = EMA(neutralized, 20)

    # 6. Final normalization
    # ZSCORE ensures robust ranking and cross-sectional consistency
    return ZSCORE(smoothed)