from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, DECAYLINEAR, SIGNEDPOWER, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for vectorised cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid').pct_change(1)
    
    # 1. Residual momentum calculation (idiosyncratic focus)
    # Using 120-day beta for robust neutralisation of market factor
    returns = adj_c.pct_change(1)
    beta = REGBETA(returns, mkt_ret, 120)
    resid_ret = returns - (beta.shift(1) * mkt_ret)
    momentum = SIGNEDPOWER(resid_ret, 0.5)

    # 2. Macro-regime tilt: align momentum with FX trend (USDRUB)
    # This captures the currency-carry regime impact on liquidity and valuation
    fx_trend = EMA(usdrub, 20)
    macro_tilt = fx_trend.rolling(20).mean()
    
    # 3. Liquidity Stress Multiplier
    # Dampen signals when transaction costs (volume/value) are high relative to volatility
    # Using volume volatility as a proxy for liquidity shocks
    vol_shock = vol / (EMA(vol, 60) + 1e-9)
    liquidity_damp = 1.0 / (1.0 + vol_shock)

    # 4. Composite Alpha with non-linear smoothing
    # Combining momentum, macro tilt and liquidity dampening
    raw_alpha = momentum * (1.0 + macro_tilt) * liquidity_damp
    
    # 5. Apply linear decay to ensure signal persistence and reduce churn
    # 60-day window chosen to align with the intended slow-rank holding period
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # 6. Final cross-sectional rank for stable long-only book construction
    # Rank creates the relative performance ordering needed for the harness
    return RANK(smoothed_alpha)