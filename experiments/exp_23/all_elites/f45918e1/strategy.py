from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_STD, EMA, RANK, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: VWAP Deviation as price pressure proxy
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Abnormal Volume: Filter for liquidity shocks using 60-day mean
    # Capturing structural shifts in liquidity helps identify regime-aware alpha
    avg_vol = vol.rolling(60, min_periods=30).mean()
    abnormal_vol = vol / (avg_vol + 1e-8)
    
    # 3. Lead-Lag: Interaction of price pressure and volume-liquidity
    signal = vwap_spread * abnormal_vol * mkt.shift(1)

    # 4. Robust Volatility Scaling: Parkinson-range to penalize high-noise intraday regimes
    # Parkinson range volatility (0.361 constant) provides a cleaner risk estimate than TS_STD
    parkinson_var = (h / lo).apply(lambda x: 0.361 * (x**2)).rolling(20).mean()
    parkinson_vol = (parkinson_var + 1e-9)**0.5
    scaled_signal = signal / parkinson_vol

    # 5. Residualization: Remove beta to isolate idiosyncratic stock-specific alpha
    # Reduced window to 60 days to match the signal's horizon
    beta = REGBETA(ret, mkt, 60)
    resid_signal = scaled_signal - beta.shift(1) * mkt

    # 6. Smoothing: Reduced EMA to 21-bar to balance turnover and signal responsiveness
    # A shorter window allows the model to respond to liquidity regimes more accurately
    smoothed = EMA(resid_signal, 21)

    # 7. Neutralization: Final cross-sectional ZSCORE to stabilize book participation
    return ZSCORE(smoothed)