from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    tvr = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns (idiosyncratic alpha)
    # Using 250-bar window for stable beta estimation
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Volatility-normalized overnight gap reversal
    # Normalizing by 20-bar volatility prevents noisy gaps from skewing signal
    raw_gap = (o / SHIFT(c, 1)) - 1
    gap_vol = TS_STD(raw_gap, 20)
    norm_gap = raw_gap / (gap_vol + 1e-6)
    
    # Dynamic liquidity pressure: VWAP distance conditioned by turnover surge
    # Abnormal turnover detects liquidity exhaustion points
    vwap = val / (vol + 1e-9)
    liquidity_pressure = (c / (vwap + 1e-9)) - 1
    abnormal_tvr = tvr / (TS_MEAN(tvr, 60) + 1e-9)
    
    # Combine signals: reversal of idiosyncratic return and microstructure pressure
    # Signals are weighted to favor mean-reverting components
    raw_signal = beta_neutral_ret - (0.5 * norm_gap) - (0.3 * liquidity_pressure * abnormal_tvr)
    
    # Apply 200-bar DECAYLINEAR to stabilize the ranking and significantly reduce turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 200)
    
    # Final cross-sectional ranking ensures stable long-only book weights
    return ZSCORE(smoothed_signal)