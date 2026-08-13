from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data alignment
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro-regime tilt: 60-day USDRUB trend influences momentum directionality
    # Captured as a multiplier to condition momentum to the FX trend regime
    usd_trend = (usdrub - SHIFT(usdrub, 60)) / (SHIFT(usdrub, 60) + 1e-9)
    macro_tilt = usd_trend.apply(lambda x: x.mask(x > 0, 1.0).mask(x <= 0, -1.0))
    
    # 2. Corwin-Schultz spread proxy (high/low squared) captures liquidity-driven noise
    # Used to penalize illiquid regimes where price moves are noise-dominated
    hl_ratio = (h / (l + 1e-9)).apply(lambda x: (x.rolling(2).apply(lambda y: (y[0] - y[1])**2)))
    spread_penalty = TS_MEAN(hl_ratio, 20)
    
    # 3. Momentum signal: Decay-weighted trend of adj_close (40-day horizon)
    # Provides persistence compared to raw return flips; better signal-to-noise
    mom = DECAYLINEAR(c, 40) / (SHIFT(c, 40) + 1e-9)
    
    # 4. Abnormal volume: Conviction indicator to scale momentum conviction
    # Ratio of current volume to 60-day median captures liquidity-flow intensity
    vol_conviction = v / (TS_MEAN(v, 60) + 1e-9)
    
    # 5. Volatility conditioning: 60-day trailing STD to normalize signal volatility
    # Prevents signal dominance (spikes) during high-volatility event windows
    vol_norm = TS_STD(c.pct_change(1), 60)
    
    # 6. Final Factor synthesis: Momentum * Macro * Flow / (Noise * Vol)
    # Combined signal scales momentum conviction by liquidity flow and macro-regime,
    # while tempering risk via spread-penalization and volatility-weighting.
    raw_factor = (mom * macro_tilt * vol_conviction) / ((spread_penalty.clip(0.001, 1.0) * vol_norm) + 1e-9)
    
    # Return cross-sectional rank for long-only book application
    return RANK(raw_factor)