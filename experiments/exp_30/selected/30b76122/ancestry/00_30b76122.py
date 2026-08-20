from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD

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
    
    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
    
    # Beta-residualization: compute trailing 250-bar beta
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Intraday microstructure signal: overnight gap reversal
    # Normalized by volatility to prevent noisy gaps from dominating
    raw_gap = (op / SHIFT(c, 1)) - 1
    gap_vol = TS_STD(ret, 20)
    overnight_gap = raw_gap / (gap_vol + 1e-9)
    
    # Combine idiosyncratic reversal with gap-reversal
    # Signals are scaled by liquidity and volatility
    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
    
    # Apply DECAYLINEAR to enforce persistent alpha capture and reduce churn
    # Increased window to 200 bars to stabilize rankings and reduce turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 200)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)