from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for daily processing
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Faster Intraday Reversal Component: 5-day EMA to capture rapid liquidity shifts
    # This targets the high decay horizon and improves signal responsiveness
    intraday_rev = - (c / o - 1.0)
    rev_signal = EMA(intraday_rev, 5)

    # 2. Residual Momentum: Beta-neutralized returns to isolate idiosyncratic drift
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mom_signal = EMA(resid_ret, 20)

    # 3. Parkinson range volatility for security-specific tail risk scaling
    # Replaces static market-wide scaling for better adaptability to asset-level regimes
    log_range = (np.log(h) - np.log(l))**2
    parkinson_vol = log_range.rolling(20).mean()
    vol_dampener = 1.0 / (1.0 + parkinson_vol)

    # 4. Composite signal generation
    # Balanced weighting to capture both reversal and momentum drivers
    raw_signal = (0.5 * ZSCORE(rev_signal) + 0.5 * ZSCORE(mom_signal)) * vol_dampener

    # 5. Final normalization ensures stationarity for the B2book projection
    # RANK ensures uniform distribution across the 50-stock liquid universe
    return RANK(raw_signal)