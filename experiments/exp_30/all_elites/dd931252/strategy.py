from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    prev_c = SHIFT(c, 1)
    o = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # VWAP estimation and liquidity pressure: (VWAP - Close) / Close
    vwap = val / vol.replace(0, float('nan'))
    divergence = (vwap - c) / c
    
    # Intraday gap reversal: microstructure mean-reversion on overnight news
    gap_reversal = -(o / prev_c - 1)

    # Amihud liquidity conditioning: (abs(ret) / value) to penalize illiquid high-impact trades
    amihud = abs(ret) / (val + 1e-9)
    liquidity_scalar = 1.0 / (1.0 + amihud.rolling(20).mean())

    # Combine divergence and gap-reversal, scaled by volatility (Parkinson proxy)
    vol_scaler = 1.0 / ((h / (l + 1e-9)).rolling(10).mean() + 1e-9)
    raw_signal = (divergence + gap_reversal) * liquidity_scalar * vol_scaler
    
    # Beta-residualization to isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt, 250)
    residual_signal = raw_signal - (SHIFT(beta, 1) * mkt)
    
    # Apply shorter 10-bar decay to improve response to microstructure shifts
    smoothed_signal = DECAYLINEAR(residual_signal, 10)
    
    # Final cross-sectional normalization for the long-only book
    return ZSCORE(smoothed_signal)