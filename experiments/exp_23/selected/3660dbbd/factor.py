from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack indicators for performant cross-sectional computation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure friction
    # Measures institutional accumulation via price-vwap divergence
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Residual Momentum
    # 30-day idiosyncractic trend isolation for better recency
    beta = REGBETA(ret, mkt, 30)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 30)

    # 3. Liquidity Penalty
    # Soft-weighting based on Amihud to suppress signal in illiquid regimes
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_penalty = RANK(-amihud)

    # 4. Integrated Alpha
    # Combine momentum and price-friction; scaled by dynamic vol
    raw_signal = (momentum - 0.5 * vwap_div) * liq_penalty
    
    # Dynamic vol normalization (30 days) to adjust to recent noise regimes
    vol_adj = TS_STD(ret, 30) + 1e-9
    final_signal = raw_signal / vol_adj

    # Final ranking ensures stable long-only book churn
    return RANK(final_signal)