from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure Component: Liquidity-conditioned drift
    # Use volume-relative turnover to dampen noise-driven reversals
    med_vol = vol.rolling(60).median()
    vol_ratio = vol / (med_vol + 1e-9)
    
    # Calculate beta-residual drift to capture idiosyncratic trends
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    
    # 2. Regime-Gating: Relative FX volatility to identify macro stress
    # Normalize current volatility by long-term mean to gauge regime shifts (Insight: threshold_tuning)
    fx_vol = fx.pct_change().rolling(20).std()
    fx_long = fx.pct_change().rolling(252).std()
    fx_gate = RANK(fx_vol / (fx_long + 1e-9))
    
    # 3. Idiosyncratic drift using 5-day slope for higher responsiveness (Insight: strategy_mutation)
    # Captures momentum breaks more quickly than a rolling sum
    drift = SLOPE_T(resid, 5)
    liquidity_drift = RANK(drift) * RANK(vol_ratio) * fx_gate

    # 4. Volatility Component: Parkinson range volatility relative to 60-day mean
    # Provides a regime-stable denominator to scale price moves
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_norm = parkinson.rolling(20).mean() / (parkinson.rolling(60).mean() + 1e-6)
    vol_adj = vol_norm.pow(0.5)

    # 5. Composite Signal Construction
    raw_signal = RANK(liquidity_drift) / (vol_adj + 1e-6)
    
    # Apply subtle power transform to emphasize tail performance
    non_linear_signal = SIGNEDPOWER(raw_signal, 1.1)

    # 6. Temporal Smoothing: Apply 10-day DECAYLINEAR for improved alpha responsiveness
    # Reduced from 25 to 10 to combat signal lag (Insight: strategy_mutation)
    smoothed = DECAYLINEAR(non_linear_signal, 10)

    # Final cross-sectional ranking with ZSCORE to normalize intensity before projection
    return RANK(smoothed)