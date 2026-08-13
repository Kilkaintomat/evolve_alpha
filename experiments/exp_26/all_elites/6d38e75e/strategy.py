from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for daily processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
    # 120-day estimation window balances regime sensitivity and stability
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Liquidity Risk: Amihud liquidity proxy for price impact capture
    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(60).median()
    
    # 3. Dynamic Volatility-Ratio: Penalize sudden volatility spikes relative to long-term trend
    log_range = np.log(h / (l + 1e-9))
    vol_short = log_range.rolling(20).mean()
    vol_long = log_range.rolling(252).mean()
    vol_ratio = vol_short / (vol_long + 1e-9)
    vol_dampener = 1.0 / (1.0 + vol_ratio.clip(0, 5))
    
    # 4. Lead-lag mechanism: Exploit information diffusion via lead-lag correlation with mkt_ret
    # Captured via cross-sectional alignment with the broad market lag
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 20)
    
    # 5. Regime Gates: Using ranked volatility to gate exposure
    usr_trend = (usdrub / usdrub.shift(20)) - 1
    regime_gate_macro = 1.0 - RANK(usr_trend.abs().rolling(60).mean())
    regime_gate_ruonia = 1.0 - RANK(ruonia.diff().abs().rolling(60).mean())
    
    # 6. Integrate Mechanism: Combine momentum, lead-lag, and risk-adjusted components
    # Non-linear interaction accounts for multi-dimensional microstructure risk
    raw_signal = resid_ret * np.log(amihud + 1.0) * vol_dampener * lead_lag * regime_gate_macro * regime_gate_ruonia
    
    # 7. Smoothing: 60-day EMA to improve signal recency as per insights
    smoothed_signal = EMA(raw_signal, span=60)
    
    # Return RANK to ensure cross-sectional stationarity and robust tail-ranking
    return RANK(smoothed_signal)