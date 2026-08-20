from __future__ import annotations
import numpy as np
import pandas as pd
from helper import EMA, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary data features for microstructure analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure: VWAP pressure (Close vs VWAP)
    # Close below/above VWAP indicates intraday accumulation/distribution pressure.
    pressure = (vwap - c) / (c + 1e-9)

    # 2. Institutional Flow Shock: Abnormal Volume
    # Ratio of current volume to 20-bar mean to identify institutional participation.
    avg_vol = EMA(vol, 20)
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 3. Microstructure volatility: High-Low range as a proxy for liquidity-adjusted volatility
    # This captures price range volatility that is less sensitive to price gaps.
    volatility = TS_STD(h - l, 20)

    # 4. Integrate signals to form a liquidity-risk-adjusted alpha
    # We weight the pressure by institutional activity and inverse volatility.
    raw_signal = RANK(pressure) * RANK(abnormal_vol) / (RANK(volatility) + 1e-9)

    # 5. Smoothing the factor to reduce turnover and transaction costs
    # EMA with 10-day lookback smooths day-to-day rank fluctuations.
    return EMA(raw_signal, 10)