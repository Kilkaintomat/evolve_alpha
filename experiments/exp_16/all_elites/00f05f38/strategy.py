from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack panel data into wide (begin x secid) frames for daily cross-sectional computations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # Calculate beta-neutralized idiosyncratic returns (45 bars) to remove IMOEX exposure
    # Shorter window (45) improves adaptability compared to 63-day window.
    beta = REGBETA(ret, mkt_ret, 45)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Calculate Parkinson volatility (high/low range) as a proxy for intraday path quality.
    # Using log of range to stabilize the distribution.
    parkinson_vol = (np.log(high) - np.log(low))**2
    path_quality = EMA(parkinson_vol, 45)
    
    # Compute signed liquidity shock as rank-normalized turnover deviation.
    # Using RANK() ensures that the signal is robust to volume outliers and limits churn.
    ema_vol = EMA(vol, 45)
    liq_shock = RANK(vol / (ema_vol + 1e-12))
    
    # Construct the final factor using residual returns interacted with rank-liquidity,
    # then normalized by the intraday path quality filter (path_quality).
    # This filters for high-conviction trends with stable intraday price action.
    raw_signal = (resid_ret * liq_shock) / (path_quality + 1e-12)
    
    # Final EMA pass (45 days) to ensure rank stability and keep signal turnover under control.
    # The moderate smoothing window balances responsiveness with turnover constraints.
    return EMA(raw_signal, 45)