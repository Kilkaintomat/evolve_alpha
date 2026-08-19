from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Beta-residualization to focus on idiosyncratic alpha
    # Using 250-bar window for stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Microstructure: Overnight gap measures sentiment, intraday pressure captures liquidity friction
    overnight_ret = (o / SHIFT(c, 1)) - 1
    intraday_pressure = (c / v) - 1
    
    # Parkinson volatility to dampen noisy signals during high-volatility regimes
    parkinson_vol = (h / (l + 1e-6)).rolling(60).mean()
    
    # Construct alpha using idiosyncratic residuals and microstructure pressure
    # Using additive components to avoid unstable product interactions
    raw_alpha = resi_ret - (0.5 * overnight_ret) - (0.5 * intraday_pressure)
    
    # Condition alpha by volatility to ensure ranking is robust across regimes
    conditioned_alpha = raw_alpha / (parkinson_vol + 1e-6)
    
    # Shorten decay horizon to 10 bars to better match intraday alpha decay
    # and reduce turnover penalty compared to 60-bar windows
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 10)
    
    # Final cross-sectional normalization for ranking robustness
    return ZSCORE(smoothed_alpha)