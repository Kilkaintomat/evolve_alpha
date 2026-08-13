from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure and momentum analysis
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Amihud-inspired illiquidity proxy.
    # Using absolute return / volume to capture systematic frictions.
    # Adding 1e-9 to avoid division by zero errors.
    illiquidity = (h - l) / (val + 1e-9)
    liquidity_score = RANK(illiquidity)
    
    # 2. Momentum: Multi-day price momentum over 20-day horizon.
    # Standard momentum proxy to capture persistent price trends.
    price_mom = RANK(c / c.shift(20) - 1.0)
    
    # 3. Macro conditioning: Interaction with USDRUB to capture systemic regime risk.
    # Using rolling correlation to adapt to changing sensitivity to FX shocks.
    fx_corr = TS_MEAN(CORR(ret, usdrub, 30), 20)
    
    # 4. Integrated Alpha: Combining momentum, liquidity, and macro factors.
    # Subtracting liquidity score from momentum to avoid liquidity traps.
    # Multiplied by macro factor to weight towards regime-aligned stocks.
    raw_alpha = (price_mom - 0.5 * liquidity_score) * (1.0 + fx_corr)
    
    # 5. Stability: Applying DECAYLINEAR to reduce turnover and stabilize the ranking.
    # Using a 60-day window to balance turnover and signal responsiveness.
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # 6. Final cross-sectional ranking for long-only book harness stability.
    return RANK(smoothed_alpha)