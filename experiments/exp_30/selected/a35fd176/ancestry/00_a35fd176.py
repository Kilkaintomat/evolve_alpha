from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for alpha construction
    adj_c = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid').iloc[:, 0] # Use market return for beta-neutralization
    
    # 1. Overnight Gap component: capture overnight price discovery
    prev_c = SHIFT(adj_c, 1)
    overnight_gap = (open_p - prev_c) / prev_c
    
    # 2. Intraday Alpha component: Beta-residualized return to isolate stock-specific skill
    daily_ret = adj_c.pct_change(fill_method=None)
    beta = REGBETA(daily_ret, mkt_ret, 60)
    resid_ret = daily_ret - beta.mul(mkt_ret, axis=0)
    
    # 3. Microstructure component: VWAP deviation captures liquidity-based pressure
    # Dividing by close to normalize for price level
    vwap_inefficiency = (close - vwap) / (close + 1e-9)
    
    # Combine signals: Alpha = (Overnight - Residual Intraday + Microstructure)
    # We use negative weights for intraday reversal and vwap inefficiency
    combined_signal = overnight_gap - (0.5 * resid_ret) - (0.5 * vwap_inefficiency)
    
    # 4. Smoothing: Long-window decay to reduce turnover costs (penalty management)
    # 60-bar window provides stable positioning consistent with liquid names
    smoothed = DECAYLINEAR(combined_signal, 60)
    
    # 5. Cross-sectional ranking: Normalize factor values to target the top 50 names
    return ZSCORE(smoothed)