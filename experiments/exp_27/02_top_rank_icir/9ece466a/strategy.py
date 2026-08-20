from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER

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
    
    # Condition idiosyncratic drift on FX volatility regime
    # High FX vol often signals liquidity stress in MOEX
    fx_vol = (fx.pct_change().rolling(20).std())
    fx_gate = RANK(fx_vol)
    
    # Liquidity drift modulated by macro-gate to target regime-stable alpha
    liquidity_drift = RANK(resid.rolling(20).sum()) * RANK(vol_ratio) * fx_gate

    # 2. Volatility Component: Parkinson range volatility relative to 60-day mean
    # Provides a regime-stable denominator to scale price moves
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_norm = parkinson.rolling(20).mean() / (parkinson.rolling(60).mean() + 1e-6)
    vol_adj = vol_norm.pow(0.5)

    # 3. Composite Signal Construction: Drift balanced by vol-scaling
    raw_signal = RANK(liquidity_drift) / (vol_adj + 1e-6)
    
    # Apply non-linear power transform to emphasize tail performance
    # This pushes high-conviction signals to the extremes of the rank
    non_linear_signal = SIGNEDPOWER(raw_signal, 2)

    # 4. Temporal Smoothing: Apply 25-day DECAYLINEAR to enforce persistence
    # Slightly tighter window to capture recent regime info efficiently
    smoothed = DECAYLINEAR(non_linear_signal, 25)

    # Final cross-sectional ranking enables stable beta-neutral projection
    return RANK(smoothed)