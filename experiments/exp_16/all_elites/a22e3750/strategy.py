from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, TS_SUM, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into (begin x secid) for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-residualization over 252 bars to isolate firm-idiosyncratic performance
    # Longer lookback (252) captures more stable relationships than the original 30-day window
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud-style illiquidity: absolute return per unit of trade value
    # This captures the cost of moving price, acting as a proxy for liquidity-constrained conviction
    amihud = np.abs(resid_ret) / (value + 1e-12)
    
    # 3. Smoothing liquidity impact over 126 bars to stabilize the denominator
    # This mitigates transient turnover spikes that previously inflated signal churn
    avg_amihud = EMA(amihud, 126)
    
    # 4. Conviction signal: resid_ret scaled by inverse of liquidity impact
    # High conviction = strong residual moves relative to liquidity cost
    conviction = resid_ret / (avg_amihud + 1e-12)
    
    # 5. Macro-regime tilt: conditioning signal on the 63-bar trend of USDRUB
    # Helps suppress factor performance in regimes adverse to the prevailing currency trend
    macro_trend = np.sign(usdrub - SHIFT(usdrub, 63))
    factor_with_macro = conviction * macro_trend

    # 6. Final smoothing (126 bars) to ensure rank stability and satisfy turnover constraints
    # Consistent with generating a slow, smooth factor required for high Martin ratios
    smoothed_factor = EMA(factor_with_macro, 126)

    # 7. ZSCORE normalization for cross-sectional ranking robustness
    return ZSCORE(smoothed_factor)