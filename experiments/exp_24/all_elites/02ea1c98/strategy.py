from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Conditioned Tilt: Align strategy with Brent trend
    # Signals improve consistency when aligned with energy sector dynamics.
    macro_tilt = RANK(brent.diff(20).rolling(60).mean())

    # 2. Microstructure: Log-normalized overnight gap signal
    # Prevents extreme gaps from overwhelming the signal rank.
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    # Parkinson range provides robust intraday volatility estimate.
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Log-scaled Amihud Liquidity Factor
    # Logarithmic transform stabilizes the liquidity signal against noise.
    amihud = np.log1p((ret.abs() / (val + 1e-9)).rolling(20).median())
    liquidity_filter = 1.0 - RANK(amihud)

    # 5. Regime Filter: Market-vol-normalized trend
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 6. Signal Synthesis: Combined components with macro tilt
    # Optimized weights to prioritize macro stability and trend persistence.
    raw_signal = (0.3 * trend_consistency + 0.2 * overnight_gap + 0.2 * liquidity_filter + 0.3 * macro_tilt)

    # 7. Recursive Smoothing: Extended decay windows to minimize churn
    # Longer memory (360/720) forces structural persistence, lowering turnover.
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 360) + 0.5 * DECAYLINEAR(raw_signal, 720)) * regime_mask

    # 8. Tail-Risk Adjustment
    # Vol-scaling helps maintain Sharpe by penalizing high-volatility lottery stocks.
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = smoothed_signal / std_adj

    # Final cross-sectional rank for stable long-only book participation
    return RANK(final_signal)