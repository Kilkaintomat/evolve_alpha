from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    div = panel['dividend'].unstack('secid')

    # 1. Responsive Beta-neutralization (20-day window for faster adaptation to regime shifts)
    beta = REGBETA(ret, mkt_ret, 20)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    # Standardizing liquidity signals with a 60-bar rolling median to handle regime shifts
    v_med = v.rolling(60).median() + 1e-9
    amihud_score = res_ret / (v + 1e-9) * (v_med / (v + 1e-9))

    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # Using continuous sigmoid dampening to suppress noisy paths without hard clipping
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))

    # 4. Seasonal Dividend Anchor (252-bar sum to align with annual payout cycles)
    div_anchor = div.rolling(252).sum() / (c + 1e-9)

    # 5. Signal Synthesis
    # Combine momentum, liquidity, and volatility stability with fundamental yield anchor
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))

    # 6. Adaptive Smoothing (120-bar DECAYLINEAR)
    # Extended window to 120 bars to optimize turnover and improve net fitness
    smoothed_trend = DECAYLINEAR(combined_signal, 120)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)