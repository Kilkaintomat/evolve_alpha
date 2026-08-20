from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_CORR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for daily processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
    # Window set to 120 days to balance regime sensitivity
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Liquidity Risk: Using log-transformed turnover for robustness against low-volume noise
    # Replaces unstable value-based Amihud ratio
    liq_factor = LOG(volume.rolling(60).median() + 1e-9)
    
    # 3. New Mechanism: Volume-Price Correlation to capture microstructure conviction
    # Diversification against standard momentum factors
    vp_corr = TS_CORR(ret, volume, 20)
    
    # 4. Parkinson volatility penalty to dampen high-volatility tail risks
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson_vol)
    
    # 5. Composite signal synthesis: Interaction of residual returns, liquidity, correlation, and vol-dampener
    # Use non-linear scaling to favor liquid, consistent names
    raw_signal = resid_ret * liq_factor * vp_corr * vol_dampener
    
    # 6. Smoothing: 30-day EMA for improved recency sensitivity and turnover reduction
    smoothed_signal = EMA(raw_signal, span=30)
    
    # Return RANK to ensure cross-sectional stationarity and robust tail-signal formation
    return RANK(smoothed_signal)