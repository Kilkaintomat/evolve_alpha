from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM instead of rigid 63-day)
    # Captures current market correlations more effectively than fixed windows
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity-adjusted momentum penalty
    # Dividing residuals by volume proxy to filter out liquidity-driven noise
    amihud_score = res_ret / (v + 1e-9)

    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # Helps suppress names with unstable price paths, improving Martin_recency
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, 5))

    # 4. Dividend Seasonality Anchor
    # Adds a structural macro-like anchor to reduce style correlation with pure momentum
    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)

    # 5. Signal Synthesis
    # Multi-component blending to balance momentum, liquidity, and stability
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))

    # 6. Adaptive Smoothing
    # 63-bar EMA acts as a low-pass filter to dampen turnover costs
    smoothed_trend = EMA(combined_signal, 63)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)