from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, DECAYLINEAR, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives needed for microstructure and macro-context
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Corwin-Schultz spread proxy: Use the log ratio of high/low as a liquidity measure
    # Higher spread indicates higher transaction costs/liquidity risk
    spread = np.log(h / (l + 1e-9))
    
    # 2. Smooth the spread over a long horizon to identify structural liquidity regimes
    # Expansion to 60 days improves stability over the previous 12-bar window
    avg_spread = EMA(spread, 60)

    # 3. Macro-trend conditioning: Calculate the local trend in USDRUB FX
    # FX movements often drive institutional flows on MOEX
    fx_trend = (fx - SHIFT(fx, 20)) / (SHIFT(fx, 20) + 1e-9)

    # 4. Synthesize alpha: Inverse liquidity-spread (lower spread = higher alpha) 
    # conditioned by the macro-regime trend
    # This captures a 'quality' alpha that favors liquid, macro-aligned stocks
    alpha = (1.0 / (avg_spread + 1e-9)) * fx_trend

    # 5. Decay-linear smoothing to enforce high rank autocorrelation (>0.9)
    # Reduces turnover significantly, addressing the high turnover regularizer penalty
    smoothed_alpha = DECAYLINEAR(alpha, 120)

    # 6. Final cross-sectional ranking to produce the alpha factor
    return RANK(smoothed_alpha)