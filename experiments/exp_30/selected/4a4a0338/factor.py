from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide frames for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns to isolate idiosyncratic momentum
    # Using 250-bar window as per standard risk-neutralization
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Apply longer-horizon smoothing to res_ret to reduce noise and improve signal stability
    # 120-bar window aligns better with the information decay horizon
    smoothed_momentum = DECAYLINEAR(res_ret, 120)
    
    # Decompose overnight gap into signed components to capture asymmetric news/liquidity reactions
    gap = (o / SHIFT(c, 1)) - 1
    gap_pos = gap.where(gap > 0, 0)
    gap_neg = gap.where(gap < 0, 0)
    
    # Replace Amihud with a relative turnover-volatility ratio for better liquidity robustness
    # This captures the interaction between volume activity and price volatility
    vol_scaler = turnover / (TS_STD(ret, 20) + 1e-9)
    
    # Combine idiosyncratic momentum with asymmetric gap signals
    # The gap components are scaled by the inverse of turnover-volatility to penalize noise
    raw_signal = smoothed_momentum - (gap_pos + gap_neg) / (vol_scaler + 1e-9)
    
    # Return ZSCORE to ensure robust, stable cross-sectional ranking
    return ZSCORE(raw_signal)