from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, DECAYLINEAR, TS_STD, CORR, RSQUARE_T, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for vectorized cross-sectional processing
    close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Decompose returns into overnight gap and intraday trend
    c_prev = close.shift(1)
    overnight = np.log(open_px / c_prev)
    intraday = np.log(close / open_px)
    
    # 2. Volume-Price Conviction: 40-day rolling correlation capturing informed flow
    price_ret = close / c_prev - 1.0
    conviction = CORR(price_ret, volume, 40)
    
    # 3. Macro Regime Filter: Use sign of 60-day trend of USDRUB
    # Using SIGN prevents over-dampening in stable regimes compared to linear trend
    fx_trend = (usdrub / usdrub.shift(60) - 1.0)
    macro_gate = SIGN(fx_trend)
    
    # 4. Path Quality Filter: RSQUARE_T of price vs time
    # Filters assets based on trend consistency to reduce noise in ranking
    trend_strength = RSQUARE_T(close, 20)
    
    # 5. Volatility Normalization: Dampens signal in high-volatility environments
    vol_damp = TS_STD(price_ret, 40)
    
    # 6. Composite Alpha Construction
    # Combine components with ZSCORE to neutralize individual scales
    # Interaction: (Overnight + Intraday) * Sign(Conviction) * MacroGate * TrendConsistency
    raw_alpha = (ZSCORE(overnight) + ZSCORE(intraday)) * ZSCORE(conviction) * macro_gate * trend_strength
    
    # 7. Apply decay-weighting for signal persistence
    # Reduced window to 10 bars to capture alpha decay more effectively
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # 8. Final cross-sectional normalization for rank-based beta-neutral construction
    # ZSCORE ensures robust ranking for beta-neutral projection
    return ZSCORE(smoothed_alpha / (vol_damp + 1e-6))