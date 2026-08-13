from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Corwin-Schultz spread proxy: liquidity/microstructure friction
    # Derived from daily high/low ratios to measure implicit transaction costs
    hl_ratio = np.log(high / low + 1e-9)
    spread_proxy = hl_ratio.rolling(5).mean()

    # 2. Parkinson Volatility: residualized volatility
    # Capture idiosyncratic volatility by removing market beta
    parkinson = (hl_ratio**2) / (4 * np.log(2))
    beta = REGBETA(ret, mkt, 250).shift(1)
    res_vol = parkinson - beta * (mkt.rolling(250).std()**2)

    # 3. Abnormal Volume: detect intense institutional rebalancing
    # Uses 5-day lookback to isolate short-term flow anomalies
    vol_ma = TS_MEAN(vol, 5)
    abnormal_vol = vol / (vol_ma + 1e-9)

    # 4. Composite Alpha: Price-volume-liquidity interaction
    # Combine microstructure measures additively for robust cross-sectional signal
    raw_signal = ZSCORE(spread_proxy) + ZSCORE(res_vol) - ZSCORE(abnormal_vol)

    # Final cross-sectional ranking provides a stable input
    # RANK ensures robustness to outliers in the beta-neutral book construction
    return RANK(raw_signal)