from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and market context
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    o = panel['open'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Residual Return vs Market
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Path Quality: Volatility-normalized trend
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)

    # 3. Macro Regime Filter (Slower scaling to avoid rapid flips)
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    vol_norm = TS_STD(mkt_ret, 60) + 1e-9
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1
    brent_trend = (brent / brent.shift(20)) - 1
    # Reduced multiplier (1.0 vs 2.5) to prevent Tanh saturation
    regime_mask = np.tanh(1.0 * (mkt_ema_fast - mkt_ema_slow) / vol_norm) * (1 + 0.2 * usdrub_trend + 0.2 * brent_trend)

    # 4. Component Construction (Additive RANKing to prevent dilution)
    raw_alpha = RANK(idiosyncratic_ret) + RANK(trend_consistency)

    # 5. Gap Alpha
    gap = np.log(o / (c.shift(1) + 1e-9))

    # 6. Optimized Blending with extended decay (200/60 vs 120/30)
    sig_core = DECAYLINEAR(raw_alpha, 200)
    sig_gap = DECAYLINEAR(RANK(gap), 60)
    
    # Final signal with regime adjustment
    final_signal = (0.7 * sig_core + 0.3 * sig_gap) * regime_mask

    return RANK(final_signal)