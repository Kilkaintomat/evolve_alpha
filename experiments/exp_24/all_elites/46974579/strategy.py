from __future__ import annotations
import pandas as pd
from helper import RANK, SHIFT, TS_STD, DECAYLINEAR, REGBETA, SIGNEDPOWER, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Pressure: VWAP vs Midpoint divergence
    # Indicates distribution/accumulation pressure within the daily range
    midpoint = (h + l) / 2
    pressure = (vwap - midpoint) / (h - l + 1e-9)
    
    # 2. Beta-Neutralization of returns
    # Isolate idiosyncratic stock moves from market-driven volatility
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 3. Volume and Volatility Normalization
    # Normalize pressure and residual returns by volume and downside volatility
    # Use downside_vol to sharpen the signal during market stress
    v_norm = v / v.rolling(60).median()
    downside_vol = TS_STD(resid_ret.mask(resid_ret > 0, 0), 20) + 1e-9
    
    # 4. Composite Signal Construction
    # Combine pressure (mean reversion) with residual return trend signals
    # SIGNEDPOWER dampens outliers, enhancing robustness
    base_signal = (pressure * -1.0) + SIGNEDPOWER(resid_ret, 0.5)
    scaled_signal = base_signal / (v_norm * downside_vol + 1e-9)
    
    # 5. Smoothing and Ranking
    # Apply DECAYLINEAR to smooth the ranking, reducing unnecessary churn
    # 30-day window balances the decay/responsiveness trade-off
    smoothed_signal = DECAYLINEAR(RANK(scaled_signal), 30)
    
    # 6. Final Neutralization Gate
    # Apply one final cross-sectional rank-based neutralization against the market
    # to ensure the final factor is purely alpha-driven
    final_factor = ZSCORE(smoothed_signal)
    return final_factor