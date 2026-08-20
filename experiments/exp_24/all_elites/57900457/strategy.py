from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and shift to local variables for processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Price-Volume Correlation: Identification of flow exhaustion
    price_vol_corr = ret.rolling(60).corr(vol.pct_change(1))
    divergence_factor = RANK(-price_vol_corr)

    # 4. Corrected Amihud Liquidity Factor
    # High Amihud indicates higher illiquidity; penalize these names by ranking them lower.
    amihud = (ret.abs() / (val + 1e-9)).rolling(252).mean()
    liquidity_filter = 1.0 - RANK(amihud)

    # 5. Adaptive Regime Filter: Macro-stability conditioner
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    fx_vol = TS_STD(usdrub.pct_change(1), 60) + 1e-9
    regime_mask = np.tanh(2.0 * (mkt_ret.rolling(20).mean() / mkt_vol) - (fx_vol * 10))

    # 6. Combined Alpha Synthesis
    raw_signal = (0.35 * trend_consistency + 0.2 * overnight_gap + 0.2 * divergence_factor + 0.25 * liquidity_filter)

    # 7. Smoothing with linear decay to reduce high turnover
    # 360-day window prioritizes recent information while enforcing low churn
    smoothed_signal = DECAYLINEAR(raw_signal, 360) * regime_mask

    # Final Tail-Risk Management: Normalize by Parkinson volatility
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Return final cross-sectional rank for long-only book participation
    return RANK(final_signal)