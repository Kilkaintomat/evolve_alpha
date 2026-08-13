from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Use 60-day residual return for regime responsiveness
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret
    mom = EMA(res_ret, 60)
    
    # 2. Liquidity Shock: Current turnover vs 60-day median
    # Signals regime shifts by highlighting abnormal volume activity
    med_v = TS_MEAN(v, 60)
    liq_shock = v / med_v.replace(0.0, np.nan)
    
    # 3. Volatility Normalization: Parkinson range for structural noise
    parkinson = (np.log(h / l + 1e-6) ** 2)
    vol_scaler = 1.0 / (TS_MEAN(parkinson, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
    
    # 4. Composite Alpha: Interaction term between momentum and liquidity shock
    # Scaling momentum by liquidity shock creates a non-linear alpha component
    raw_signal = RANK(mom * (1.0 + RANK(liq_shock))) * vol_scaler
    
    # 5. Smoothing: DECAYLINEAR(60) reduces churn and prevents signal overfitting
    # Linear decay is more robust than EMA for persistent alpha trends
    return DECAYLINEAR(raw_signal, 60)