from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. New Mechanism: Overnight Gap-Reversal conditioned on FX volatility
    # Captures overnight information leakage; inverse relationship with gap size is common
    gap = (open_p / close.shift(1)) - 1.0
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    fx_vol = fx_ret.rolling(60).std()
    gap_signal = -1.0 * gap / (fx_vol + 1e-4)

    # 2. Microstructure: Corwin-Schultz proxy (TS_MEAN of HL squared)
    # Captures liquidity friction as a structural alpha source
    hl_proxy = np.log(panel['high'].unstack('secid') / (panel['low'].unstack('secid') + 1e-6))**2
    micro_signal = -1.0 * TS_MEAN(hl_proxy, 20)

    # 3. Lottery/Risk Filter: Use skewness in ret to penalize assets with fat right tails
    # Helps avoid 'lottery' stocks that often underperform long-term
    skew_penalty = -1.0 * ret.rolling(60).skew()

    # 4. Composite Alpha Construction
    # Blend microstructure and gap-reversal; avoid heavy reliance on long-decay momentum
    raw_signal = (0.6 * gap_signal) + (0.4 * micro_signal) + (0.2 * skew_penalty)

    # 5. Final Stabilization: EMA smoothing to dampen signal turnover
    # Target high signal autocorrelation (>=0.9) to minimize turnover costs
    final_signal = EMA(raw_signal, 10)

    # 6. Rank-based normalization for stability
    # Rank ensures cross-sectional consistency across time
    return RANK(final_signal)