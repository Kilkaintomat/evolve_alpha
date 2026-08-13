from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, CORR, ZSCORE, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for microstructure and macro-conditioning
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: Price-to-VWAP divergence captures mean-reversion
    # We use SIGNEDPOWER to amplify tail-risk signals which often precede reversals
    price_pressure = (vwap - c) / (c + 1e-9)
    pressure_signal = SIGNEDPOWER(price_pressure, 2)

    # 2. Liquidity: Amihud-like penalty to down-weight noise
    # Using rolling median to smooth out idiosyncratic liquidity shocks
    illiquidity = (ret.abs() / (v + 1e-9)).rolling(60).median()
    liquidity_adj = 1.0 / (1.0 + RANK(illiquidity))

    # 3. Macro Regime: BRENT trend sensitivity as a regime-aware alpha tilt
    # Captures sensitivity to energy-sector risk prevalent in the MOEX index
    brent_trend = (brent / brent.shift(20)) - 1.0
    macro_tilt = CORR(ret, brent_trend, 60)

    # 4. Non-Linear Interaction: Combine pressure with liquidity and macro
    # The multiplication forces a regime-dependent ranking that isn't just momentum
    raw_alpha = pressure_signal * liquidity_adj * macro_tilt

    # 5. Decay: Reduced to 15-bar window to increase sensitivity to microstructure
    # This addresses the under-responsiveness noted in previous iterations
    smoothed_alpha = DECAYLINEAR(raw_alpha, 15)

    # 6. Final normalization to cross-sectional ranks for stable long-only delivery
    return RANK(smoothed_alpha)