from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, EMA, RANK, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs to perform cross-sectional calculations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Beta-Residual Return: Calculate idiosyncratic component to isolate pure alpha
    # Using 252-window for stable beta estimation as per guidance
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Microstructure: VWAP deviation as an inefficiency proxy
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 3. Amihud Liquidity Proxy: Capture microstructure friction
    # Use residual returns to ensure liquidity proxy isn't just beta-junk
    abs_res_ret = resid_ret.abs()
    amihud = abs_res_ret / (vol + 1e-8)
    liq_proxy = np.log1p(RANK(amihud))
    
    # 4. Dynamic Scaling: Incorporate volume trends to capture liquidity regimes
    vol_norm = vol / TS_MEAN(vol, 60)
    signal_raw = vwap_spread * liq_proxy * np.log1p(vol_norm)

    # 5. Volatility-Adjusted Mean Reversion: Penalize high path noise
    # Use TS_STD to dampen signals for noisy, high-volatility names
    path_noise = TS_STD(signal_raw, 20) + 1e-9
    mean_rev = (signal_raw - signal_raw.rolling(21).mean()) / path_noise

    # 6. Smoothing: Increase EMA window to 50 to lower churn and turnover cost
    # 50-day window balances responsiveness with turnover regularizer improvements
    smoothed_signal = EMA(mean_rev, 50)

    # 7. Final Ranking: Cross-sectional rank ensures market-neutrality and boundedness
    return RANK(smoothed_signal)