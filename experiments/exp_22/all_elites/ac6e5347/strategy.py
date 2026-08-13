from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into cross-sectional matrix form
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    adj_close = panel['adj_close'].unstack('secid')

    # 1. Beta-Neutral Residual Returns: Use 252-day window for robust beta estimation
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Lead-Lag Information Diffusion: Correlate stock return with lagged market return
    # This captures the speed at which individual stocks process market information
    lead_lag = CORR(resid_ret, mkt_ret.shift(1), 60)

    # 3. Liquidity Anomaly: Rank-based Amihud proxy to penalize high cost-to-trade
    # Using volume-weighted RUB value provides a cleaner signal than raw ret/val
    amihud = RANK(ret.abs() / val)

    # 4. Volatility Scaling: Normalized volatility to dampen high-noise regimes
    vol_damp = ZSCORE(ret.rolling(20).std())

    # 5. Composite Alpha Construction: Interaction of lead-lag and liquidity
    # Using ZSCORE and RANK to ensure distribution stability; liquidity gates the lead-lag signal
    raw_signal = (ZSCORE(lead_lag) * (1.0 - amihud)) / (vol_damp + 1e-9)

    # 6. Smoothing: 40-day EMA to reduce signal turnover and align with information decay
    # Longer smoothing window (40) lowers the rank-autocorrelation and turnover regularizer impact
    return EMA(raw_signal, 40)