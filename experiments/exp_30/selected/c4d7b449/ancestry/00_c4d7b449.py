from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide frames (begin x secid)
    # adj_close is preferred for momentum calculation to avoid dividend noise
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns to isolate idiosyncratic alpha
    # Use 250-bar window for stable beta estimation
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Introduce LEAD-LAG mechanism: capture sensitivity to previous day's market move
    # This helps improve beta-neutral book performance
    lead_lag = res_ret * SHIFT(mkt_ret, 1)
    
    # Parkinson Volatility: range-based volatility proxy
    # High range relative to the rolling median suggests noisy regimes
    parkinson_vol = (h / l).rolling(20).median()
    vol_weight = 1.0 / (parkinson_vol + 1e-9)
    
    # Calculate liquidity-adjusted momentum scaled by volatility regime
    adv = v.rolling(20).median()
    liquidity_tilt = v / (adv + 1e-9)
    momentum = res_ret * liquidity_tilt * vol_weight
    
    # Overnight gap reversal: gap between close and open
    # Reversing this captures short-term microstructure mean-reversion
    overnight_gap = (o / SHIFT(c, 1)) - 1
    
    # Combine mechanisms: momentum tilt + lead-lag + gap reversal
    # Negating the combination to capture mean-reversion in gaps
    raw_alpha = (momentum + lead_lag) - overnight_gap
    
    # Final smoothing: reduced decay window (12 bars) to improve recency/agility
    # Addresses the high turnover/lag issues identified in parent metrics
    smoothed_alpha = DECAYLINEAR(raw_alpha, 12)
    
    # Return ZSCORE to provide consistent cross-sectional ranking
    return ZSCORE(smoothed_alpha)