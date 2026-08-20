from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Momentum: Capture 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Liquidity proxy: Amihud relative to turnover to capture microstructure
    amihud = ret.abs() / (turnover + 1e-8)
    liq_proxy = RANK(amihud)
    
    # 3. Parkinson Volatility: Measure of intraday dispersion
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
    
    # 4. Regime Scaling: Dampen signals during high FX volatility to improve consistency
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Liquidity-Risk Premium
    liq_risk = resid_ret * liq_proxy * range_inv * regime_adj
    
    # 6. Volatility adjustment for signal normalization
    vol_adj = TS_STD(ret, 20) + 1e-9
    norm_resid = liq_risk / vol_adj

    # 7. Smoothing to reduce turnover: Increased window to 90 to stabilize ranks
    smoothed_signal = DECAYLINEAR(norm_resid, 90)
    
    # Normalizing with ZSCORE for robust cross-sectional ordering
    return ZSCORE(smoothed_signal)