from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, TS_CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Beta-neutral residual return to focus on idiosyncratic signals
    # Regression window of 252 days is standard for stable beta estimation
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity/Volume Mechanism (Amihud Proxy)
    # Captures price impact per unit of ruble value traded
    amihud = (idiosyncratic_ret.abs() / (value + 1e-9)).rolling(60).median()

    # 3. Microstructure Conviction: Volume-Price Correlation
    # Measures the coherence of price moves with volume flow
    pv_corr = TS_CORR(idiosyncratic_ret, volume, 60)

    # 4. Composite Alpha signal
    # Combining liquidity risk (Amihud) and conviction (PV correlation)
    # Rank-transform components to ensure signal stability and robust combining
    raw_signal = RANK(amihud) * RANK(pv_corr)

    # 5. Long-memory smoothing to enforce low turnover and style-drift resistance
    # 60-day decay matches the decay horizon for higher persistence
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Final cross-sectional ranking
    return RANK(smoothed_signal)