from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Microstructure: Corwin-Schultz spread proxy (high/low price ratio volatility)
    # Extended window to 20 days for more stable liquidity estimation
    beta_cs = (np.log(high / (low + 1e-9))**2).rolling(20).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    liquidity_factor = RANK(-spread)

    # 4. Liquidity-Volume Interplay: Abnormal volume ratio
    vol_med = vol.rolling(60).median() + 1e-9
    abnormal_vol = RANK(vol / vol_med)

    # 5. Regime Filter: Z-score normalized market momentum
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = (mkt_mom / mkt_vol).clip(-2, 2) / 2.0

    # 6. Signal Synthesis: Combined trend, gap, liquidity, and abnormal volume
    raw_signal = (0.25 * trend_consistency + 0.25 * overnight_gap + 0.25 * liquidity_factor + 0.25 * abnormal_vol)

    # 7. Smoothing: Single 504-bar DecayLinear to minimize turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 504) * regime_mask

    # 8. Risk Management: Drawdown-based dampener
    # Avoids stocks with deep 60-day drawdowns to improve Martin metric
    rolling_max = c.rolling(60).max() + 1e-9
    drawdown = (c - rolling_max) / rolling_max
    final_signal = smoothed_signal * (1.0 + drawdown.clip(-0.5, 0))

    return RANK(final_signal)