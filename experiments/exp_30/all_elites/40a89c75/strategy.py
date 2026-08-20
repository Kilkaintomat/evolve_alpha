from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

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
    
    # Calculate liquidity pressure proxy: vwap/price ratio
    vwap = val / (vol + 1e-9)
    liquidity_pressure = vwap / (adj_c + 1e-9)
    
    # Dynamic volume-weighted pressure: normalize by recent volume trend to find exhaustion
    avg_vol = vol.rolling(60).mean()
    rel_vol = vol / (avg_vol + 1e-9)
    pressure_adj = liquidity_pressure * rel_vol
    
    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
    
    # Beta-residualization: compute trailing 250-bar beta
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Intraday microstructure signal: overnight gap reversal
    overnight_gap = (op / SHIFT(c, 1)) - 1
    
    # Combine idiosyncratic reversal with gap-reversal
    # Use a longer window (120) to smooth the signal and reduce turnover
    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((pressure_adj + 1e-6) * (parkinson_vol + 1e-6))
    
    # Apply DECAYLINEAR 120 to enforce persistent alpha and lower churn
    smoothed_signal = DECAYLINEAR(raw_signal, 120)
    
    # Final cross-sectional ranking ensures stable long-only book weights
    return ZSCORE(smoothed_signal)