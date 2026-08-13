from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Idiosyncratic Residual Momentum: Captures alpha independent of market beta
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret
    mom_20 = resid_ret.rolling(20).mean()

    # 2. Overnight Gap: Microstructure signal capturing overnight diffusion
    prev_close = SHIFT(close, 1)
    overnight_gap = (open_p - prev_close) / (prev_close + 1e-9)

    # 3. Liquidity Shock: Abnormal volume to identify high-conviction moves
    # Volume-based liquidity shocks help filter out noise from low-turnover regimes
    vol_ema = EMA(volume, 60)
    abnormal_vol = volume / (vol_ema + 1e-9)

    # 4. Composite signal generation
    # Combining residual momentum (trend), overnight gap (microstructure), and volume (conviction)
    # Normalizing components via ZSCORE ensures balanced contribution across the cross-section
    raw_signal = (ZSCORE(mom_20) + ZSCORE(overnight_gap)) * ZSCORE(abnormal_vol)

    # 5. Hybrid Smoothing: EMA(20) provides a balance between reactivity and persistence
    # This addresses the rigid, overly slow turnover of the previous volatility-based model
    signal = EMA(raw_signal, 20)

    # 6. Final cross-sectional ranking
    return ZSCORE(signal)