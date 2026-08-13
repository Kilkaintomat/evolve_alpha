from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price/volume primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Trend Momentum: Increased persistence to 180 days to reduce turnover.
    # Using DECAYLINEAR for volume weighting (conviction-based) ensures smoother signal evolution.
    vol_baseline = DECAYLINEAR(vol, 60)
    trend = DECAYLINEAR(ret * (vol / (vol_baseline + 1e-9)), 180)

    # 2. Volatility Dampener: Parkinson range to capture intraday noise.
    # High volatility suggests low-quality trends; rescaling momentum here improves signal stability.
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 3. Microstructure Filter: Close-to-VWAP divergence proxy.
    # Mean-reversion component hedges against momentum extremes and market exhaustion.
    vwap = panel['vwap'].unstack('secid')
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Macro-Regime Tilt: Adapt momentum bias to Brent/Energy price trends.
    # This macro-conditioning helps the factor differentiate regime performance.
    macro_trend = brent.diff(60).rolling(60).mean()
    macro_tilt = np.sign(macro_trend)

    # 5. Signal Synthesis: Combine trend, reversion, and volatility-gating.
    # Normalize components using ZSCORE to allow balanced cross-sectional combination.
    raw_signal = (0.6 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion)) * vol_gate * (1.0 + 0.2 * macro_tilt)

    # 6. Final Ranking for Beta-Neutral book execution.
    # RANK ensures a neutral cross-sectional distribution, essential for the B2 book projection.
    return RANK(raw_signal)