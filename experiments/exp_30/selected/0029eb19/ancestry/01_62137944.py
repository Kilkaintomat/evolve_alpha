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
    usdrub = panel['usdrub'].unstack('secid')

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
    overnight_gap = (op / SHIFT(c, 1)) - 1
    
    # Combine idiosyncratic reversal with gap-reversal
    # Signals are scaled by liquidity and volatility to normalize contribution
    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
    
    # Apply regime-switching bias using USDRUB trend to adjust for macro sensitivity
    # This helps modulate signal strength based on FX volatility environments
    usdrub_trend = (usdrub / SHIFT(usdrub, 20)) - 1
    regime_bias = (usdrub_trend.abs() > 0.01).astype(float)
    raw_signal = raw_signal * (1 + regime_bias)
    
    # Apply longer DECAYLINEAR to enforce persistence and reduce churn
    # 180-bar window provides significant stability against turnover penalties
    smoothed_signal = DECAYLINEAR(raw_signal, 180)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)