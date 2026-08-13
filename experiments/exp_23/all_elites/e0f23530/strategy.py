from __future__ import annotations
import pandas as pd
from helper import EMA, TS_MAX, TS_MIN, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data fields for vectorized cross-sectional operations.
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    dy = panel["div_yield"].unstack("secid")
    
    # Normalize close within the 30-day range to identify mean-reversion zones.
    hl_range = TS_MAX(h, 30) - TS_MIN(lo, 30)
    raw_oscillator = (c - TS_MIN(lo, 30)) / (hl_range + 1e-8)
    
    # Liquidity-weighted oscillator to capture volume-price divergence.
    # Using rank-based volume normalization to mitigate outlier sensitivity.
    v_norm = RANK(v) / RANK(v).rolling(20, min_periods=10).mean()
    volume_weighted_signal = raw_oscillator * v_norm
    
    # Volatility normalization stabilizes the signal across regimes.
    # Dividing by rolling std deviation helps suppress high-volatility noise.
    vol_norm_signal = volume_weighted_signal / (TS_STD(c, 20) + 1e-8)
    
    # Blending with div_yield to diversify away from pure price momentum.
    # This reduces style correlation and introduces macro-structural components.
    combined_signal = 0.7 * vol_norm_signal + 0.3 * RANK(dy)
    
    # EMA smoothing with 10-bar horizon balances information decay and turnover cost.
    # Shorter window than previous versions to improve responsiveness to recent market shifts.
    return EMA(combined_signal, 10)