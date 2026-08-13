from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for vectorized cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Beta-residualized returns for firm-specific alpha
    # Window of 120 days maintains regime sensitivity while reducing noise
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Add structural independence via Price-Volume correlation
    # This captures conviction in trend movements, diversifying beyond simple momentum
    pv_conviction = TS_CORR(ret, vol, 20)
    
    # 3. Liquidity Risk proxy: Amihud-like measure for price impact
    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(60).median()
    
    # 4. Volatility damping via Parkinson measure to penalize high-vol junk
    # Log-range provides a stable volatility proxy relative to daily price drift
    parkinson_vol = np.sqrt((np.log(h / (l + 1e-9))**2).rolling(60).mean())
    vol_dampener = 1.0 / (1.0 + parkinson_vol)
    
    # 5. Integrate mechanisms: Idiosyncratic return modulated by conviction and risk
    # Signedpower ensures stability against extreme idiosyncratic outliers
    base_signal = np.sign(resid_ret) * (resid_ret.abs()**0.5) * (1.0 + pv_conviction)
    raw_signal = base_signal * np.log(amihud + 1.0) * vol_dampener
    
    # 6. Smoothing: Reduced span to 30 to improve signal recency and reduce lag
    # This balances the turnover regularizer against the need for swift information diffusion
    smoothed_signal = EMA(raw_signal, span=30)
    
    # Final cross-sectional rank scaling for portfolio implementation
    return RANK(smoothed_signal)