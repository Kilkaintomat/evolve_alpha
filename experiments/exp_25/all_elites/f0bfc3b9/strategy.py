from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, TS_MEAN, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for microstructure and conviction analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Pressure: capture deviation from VWAP
    # Using (c-vwap)/c as a stable percentage variation metric
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Intraday Conviction Gate: normalize by daily range
    # High range volatility indicates noise, low range indicates conviction
    range_val = (h - l + 1e-9)
    vol_norm_pressure = pressure / range_val

    # 3. Liquidity Shock Mechanism
    # Use ZSCORE of abnormal volume to isolate liquidity shocks from baseline volume patterns
    avg_vol20 = TS_MEAN(vol, 20)
    abn_vol = vol / (avg_vol20 + 1e-9)
    liquidity_gate = ZSCORE(abn_vol)
    
    # Combine pressure with liquidity conviction
    raw_signal = vol_norm_pressure * liquidity_gate

    # 4. Temporal Smoothing
    # Increased window to 60 days to stabilize turnover and reduce regularizer drag
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 5. Market Regime Bias
    # Align signal direction with the 20-bar IMOEX trend to improve RankICIR
    mkt_trend = SIGN(TS_MEAN(mkt_ret, 20))
    bias_signal = smoothed * mkt_trend

    # 6. Final Cross-Sectional Ranking
    # ZSCORE keeps the distribution stable for rank-based selection
    return ZSCORE(bias_signal)