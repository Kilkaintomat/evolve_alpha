from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    op = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate liquidity pressure proxy (VWAP vs price)
    vwap = val / (vol + 1e-9)
    liquidity_pressure = vwap / (adj_c + 1e-9)
    
    # Parkinson volatility proxy (60-bar) using log-squared range for robust noise scaling
    # High-range volatility indicates regime instability; dampens signal in volatile regimes
    parkinson_vol = (LOG(hi / (lo + 1e-9))**2).rolling(60).mean()
    
    # Beta-residualization: compute trailing 250-bar beta
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Intraday microstructure signal: overnight gap reversal
    # Captures mean reversion of the overnight return jump
    overnight_gap = (op / SHIFT(c, 1)) - 1
    
    # Combine idiosyncratic reversal with gap-reversal
    # Signals are scaled by liquidity and robust volatility
    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
    
    # Apply 250-bar DECAYLINEAR to enforce persistent alpha and reduce churn
    # Longer window stabilizes the cross-sectional ranking
    smoothed_signal = DECAYLINEAR(raw_signal, 250)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)