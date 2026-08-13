from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for vectorised computation
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Adaptive Volatility Regime-Gate: Parkinson range for risk-weighting
    # Using a rolling 60d Parkinson range to measure intraday volatility and calibrate signal intensity
    parkinson_vol = ((np.log(high) - np.log(low))**2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + EMA(parkinson_vol, 60))

    # 2. Liquidity weighting to dampen noise in thin names
    # We bias the signal toward names with above-average liquid turnover
    avg_vol = TS_MEAN(volume, 60)
    liq_weight = volume / (avg_vol + 1e-6)

    # 3. Overnight Gap Signal: Captures structural mean-reversion
    # Smoothed with 60d EMA to reduce sensitivity to outlier returns
    gap = np.log(open_px / close.shift(1).replace(0, np.nan))
    gap_signal = EMA(gap, 60)

    # 4. Intraday Microstructure Pressure: Mean Reversion
    # Measures cost-to-VWAP divergence, weighted by liquidity to ensure execution feasibility
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 5. Composite Alpha Synthesis
    # Use dynamic weights based on vol_gate responsiveness; preserve signal quality
    raw_signal = (0.2 * RANK(gap_signal)) - (0.5 * RANK(pressure)) * liq_weight
    alpha_gated = raw_signal * vol_gate

    # 6. Market Neutralization: Residualize to ensure pure alpha signal
    # Subtract beta to isolate stock-specific skill from market-wide movements
    beta = REGBETA(ret, mkt, 60)
    resid_alpha = alpha_gated - (beta.shift(1) * mkt)

    # 7. Final cross-sectional normalization
    # ZSCORE forces consistent tails, essential for the B2 book engine projection
    return ZSCORE(resid_alpha)