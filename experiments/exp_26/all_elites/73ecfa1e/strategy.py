from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, DECAYLINEAR, TS_STD, CORR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for vectorized cross-sectional processing
    close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Decompose returns into overnight gap and intraday trend
    # Captured separately to isolate microstructure alpha
    c_prev = close.shift(1)
    overnight = np.log(open_px / c_prev)
    intraday = np.log(close / open_px)
    
    # 2. Volume-Price Conviction: 40-day rolling correlation capturing informed flow
    price_ret = close / c_prev - 1.0
    conviction = CORR(price_ret, volume, 40)
    
    # 3. Macro Regime Filter: Use 60-day trend of USDRUB
    # Amplifies alpha during strong directional FX regimes
    fx_trend = (usdrub / usdrub.shift(60) - 1.0)
    macro_gate = 1.0 + fx_trend
    
    # 4. Volatility Normalization: Parkinson range (high/low proxy) if available or STD of returns
    # Dampens signal in high-volatility environments to stabilize recency-weighted performance
    vol_damp = TS_STD(price_ret, 40)
    
    # 5. Composite Alpha Construction
    # Combine components with ZSCORE to neutralize individual scales
    # Interaction: (Overnight + Intraday) * Conviction * MacroGate
    raw_alpha = (ZSCORE(overnight) + ZSCORE(intraday)) * ZSCORE(conviction) * macro_gate
    
    # 6. Apply decay-weighting for signal persistence
    # DECAYLINEAR(20) balances responsiveness and stability better than EMA(60)
    smoothed_alpha = DECAYLINEAR(raw_alpha, 20)
    
    # 7. Final cross-sectional normalization for rank-based beta-neutral construction
    # ZSCORE ensures robust ranking for beta-neutral projection
    return ZSCORE(smoothed_alpha / (vol_damp + 1e-6))