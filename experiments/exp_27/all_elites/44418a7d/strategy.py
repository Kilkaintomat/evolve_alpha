from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Institutional Execution Pressure: VWAP-to-Close deviation
    # Measures if the stock closed at a premium or discount relative to its volume-weighted average
    # This captures short-term institutional execution sentiment/pressure
    vwap_deviation = (close - vwap) / (vwap + 1e-9)
    
    # 2. Volume-Price Interaction: Measures the strength of price trend participation
    # A 15-bar rolling correlation between returns and volume indicates institutional participation bias
    # High correlation implies conviction-driven moves, useful for identifying alpha reversals or trends
    flow_conviction = CORR(ret, volume, 15)
    
    # 3. Composite Signal: Interacting execution pressure with volume conviction
    # Multiplying the two forces signals that align execution pressure with volume participation
    # This combination avoids the style crowding of pure liquidity or pure momentum factors
    raw_signal = vwap_deviation * flow_conviction

    # 4. Temporal Smoothing: 20-bar DECAYLINEAR reduces lag compared to 126-bar EMA
    # This shift increases signal agility while still effectively managing turnover
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 5. Final Cross-Sectional Ranking: Standardize for beta-neutral projection stability
    # RANK ensures the signal input is robust to extreme outliers in the beta-neutral book construction
    return RANK(smoothed)