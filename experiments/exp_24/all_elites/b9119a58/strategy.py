from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional operations; using adj_close for continuity
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: VWAP divergence (mean-reversion of relative price pressure)
    # Captures immediate price discovery stress relative to volume-weighted benchmarks
    pressure = (c - vw) / (c + 1e-9)

    # 2. Reversal: 21-day decay-weighted mean-reversion to capture lower-frequency shifts
    # Decay window (21) filters transient noise compared to previous 5-day window
    reversal = -1.0 * DECAYLINEAR(ret, 21)

    # 3. Risk Normalization: Parkinson volatility (high-low squared)
    # Normalizes alpha signal by intraday risk regime to avoid signal instability
    parkinson_vol = ((h - l) / (c + 1e-9))**2
    vol_norm = parkinson_vol.rolling(20, min_periods=5).mean() + 1e-6

    # 4. Integrate signals: Combine pressure and reversal with vol-scaling and liquidity filtering
    # Standardize via ZSCORE to prevent single-signal dominance; weight by turnover to avoid liquidity noise
    combined_signal = (ZSCORE(pressure) + ZSCORE(reversal)) / vol_norm
    liquid_signal = combined_signal * (1.0 / (turnover.rolling(20).mean() + 1e-9))

    # 5. Beta Neutralization: Isolate idiosyncratic skill
    # Residualizing helps the long-only book stay index-neutral, improving consistency
    beta = REGBETA(ret, mkt, 60)
    res_signal = liquid_signal - (beta.shift(1) * mkt)

    # 6. Final cross-sectional rank for long-only book construction
    return RANK(res_signal)