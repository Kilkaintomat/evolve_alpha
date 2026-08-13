from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro-condition: USDRUB volatility as a regime proxy
    # We use this to scale the whole signal, dampening activity during FX-driven shocks
    fx_vol = usdrub.pct_change().rolling(20).std()
    regime_filter = 1.0 / (fx_vol + 1e-6)
    
    # 2. Trend Quality: R-squared of price over 60 days
    # High R-squared indicates persistent trends, less noisy than simple returns
    trend_q = RSQUARE_T(c, 60)
    
    # 3. Structural Momentum: 60-day returns, trend-weighted
    # Using 60-day window to reduce turnover and focus on slow-diffusion alpha
    mom = (c / c.shift(60) - 1.0) * trend_q
    
    # 4. Liquidity weighting to ensure we only trade deep names
    # Use 60-day average ruble volume
    liq = TS_MEAN(v, 60)
    
    # 5. Combined Signal
    # Normalize components cross-sectionally to ensure equal contribution
    signal = RANK(mom) * RANK(liq) * regime_filter
    
    # 6. Final smoothing to reduce transaction costs
    # Horizon is set to 60 days to match the momentum window and reduce turnover
    return DECAYLINEAR(signal, 60)