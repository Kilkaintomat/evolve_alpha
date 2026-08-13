from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, SHIFT, SLOPE_T, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure and trend analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. VWAP Mean Reversion: Captures intraday price-value divergence
    # Pressure is negative when price is above VWAP, signaling potential reversion
    vwap_pressure = -(c - vwap) / (c + 1e-9)

    # 2. Trend-Aware Overnight Sentiment: Captures gap drift from the previous close
    # Multiplied by 5d slope to ensure alignment with recent price momentum
    trend_gate = np.sign(SLOPE_T(c, 5))
    gap = ((o / (c_lag + 1e-9)) - 1.0) * trend_gate

    # 3. Dynamic Liquidity and Volatility Scaling
    # Parkinson range for volatility, 20d rank for relative turnover
    log_range = np.log(h / (l + 1e-9))
    vol_norm = log_range.rolling(10).mean() + 1e-9
    # Use 20d rank turnover to handle lumpy liquidity regimes adaptively
    turnover_rank = TS_RANK(val, 20)
    
    # 4. Composite Alpha Generation
    # Interaction between microstructure pressure and trend-filtered gap
    # Damped by short-term vol and scaled by relative turnover rank
    raw_signal = (vwap_pressure + gap) / (vol_norm + 1e-9) * turnover_rank
    
    # 5. Signal Persistence and Ranking
    # Reduced EMA to 10 days to better match the 1.1d decay horizon
    # This balances immediate reactivity with necessary noise reduction
    smoothed = EMA(raw_signal, 10)
    
    # RANK ensures cross-sectional stability for beta-neutral projection
    return RANK(smoothed)