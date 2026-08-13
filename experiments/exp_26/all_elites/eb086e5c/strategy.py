from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for daily processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
    # Kept 120-day beta window as it showed robust regime sensitivity
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Liquidity Risk: Amihud proxy for price impact
    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(60).median()
    
    # 3. Microstructure & Lead-Lag Components
    # New mechanism: volume-price correlation to identify conviction 
    # New mechanism: lead-lag correlation to capture market information diffusion
    vol_price_corr = TS_CORR(ret, volume, 20)
    mkt_lead_lag = TS_CORR(ret, mkt_ret.shift(1), 20)
    
    # 4. Volatility Dampening
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson_vol)
    
    # 5. Integrate Mechanisms: Combine residual momentum with microstructure indicators
    # Multiplicative interaction dampens weak or high-volatility signals
    raw_signal = resid_ret * (1 + vol_price_corr) * (1 + mkt_lead_lag) * np.log(amihud + 1.0) * vol_dampener
    
    # 6. Smoothing: Reduced EMA span to 30 for better recency-adjusted performance
    # Shorter span addresses excessive autocorrelation (0.965) and improves signal turnover
    smoothed_signal = EMA(raw_signal, span=30)
    
    # Return RANK ensures stationarity across the 50-stock cross-section
    return RANK(smoothed_signal)