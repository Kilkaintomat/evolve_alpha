from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and liquidity primitives
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Multi-horizon momentum (20/60/120) to capture decay stages
    mom_short = (c / SHIFT(c, 20)) - 1
    mom_long = (c / SHIFT(c, 120)) - 1
    trend = (mom_short + mom_long) / 2

    # 2. Daily range volatility as a microstructure proxy
    range_vol = (h - l) / (c + 1e-9)
    
    # 3. Liquidity weighting using relative volume
    avg_v = TS_MEAN(v, 60)
    rel_v = v / (avg_v + 1e-9)
    
    # 4. FX regime modulator (sign of FX change to define systemic risk)
    fx_regime = (usdrub / SHIFT(usdrub, 60)) - 1
    
    # Combine: Momentum * Liquidity * Volatility proxy (negative vol bias for quality)
    # The microstructure signal captures risk premiums in liquid names
    raw_alpha = trend * rel_v * (1.0 - EMA(range_vol, 20)) * fx_regime
    
    # 5. Smoothing: Increase span to 60 to stabilize turnover and reduce churn
    smoothed = EMA(raw_alpha, span=60)
    
    # 6. Final normalization via ZSCORE to maintain cross-sectional stability
    # This prevents extreme outliers from dominating the beta-neutral book
    return ZSCORE(smoothed)