from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive data components
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ruonia = panel['ruonia'].unstack('secid')
    
    # 1. Macro Sensitivity: Signal based on RUONIA cycle beta, using 20-bar window for agility
    macro_beta = TS_CORR(ret, ruonia, 20)
    
    # 2. Risk-adjusted Residual: Parkinson-volatility-scaled residual return
    # Parkinson range as range-vol proxy for idiosyncratic activity
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    parkinson = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    resid_vol_adj = resid_ret / (parkinson.rolling(20).mean().replace(0, np.nan) + 1e-9)
    
    # 3. Dynamic Liquidity Gate: Flip momentum sign in low-liquidity regimes
    # Captures reversal effects (common in illiquid names) using Amihud proxy
    amihud = (ret.abs() / val).rolling(20).mean()
    liquidity_regime = (RANK(amihud) > 0.5).replace({True: -1, False: 1})
    
    # 4. Composite signal generation
    # Combine macro sensitivity with vol-adjusted momentum, gated by liquidity state
    raw_signal = (ZSCORE(resid_vol_adj) + ZSCORE(macro_beta)) * liquidity_regime
    
    # 5. Smoothing with 15-day EMA to balance responsiveness and turnover penalty
    # 15-day window specifically targeted to decouple from slow regime persistence
    return RANK(EMA(raw_signal, 15))