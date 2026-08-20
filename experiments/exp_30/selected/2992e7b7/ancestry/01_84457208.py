from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide panels for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    op = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate liquidity pressure (VWAP vs price)
    vwap = val / (vol + 1e-9)
    liquidity_pressure = vwap / (adj_c + 1e-9)
    
    # Parkinson volatility (20-bar) for dynamic noise scaling
    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
    
    # Compute trailing 250-bar beta for residual returns
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Microstructure signal: overnight gap reversal
    overnight_gap = (op / SHIFT(c, 1)) - 1
    
    # Lead-lag term: correlation between stock residual returns and market returns
    # Captures cross-sectional lead-lag effects to enhance residual predictability
    lead_lag = CORR(beta_neutral_ret, mkt_ret, 60)
    
    # Combine idiosyncratic reversal, gap-reversal, and lead-lag indicator
    # Signals are scaled by liquidity and volatility
    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
    raw_signal = (idiosyncratic_reversal - overnight_gap + lead_lag) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
    
    # Apply DECAYLINEAR to enforce persistent alpha capture and reduce churn
    # Window increased to 200 to significantly lower turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 200)
    
    # Return ZSCORE for robust cross-sectional ranking
    return ZSCORE(smoothed_signal)