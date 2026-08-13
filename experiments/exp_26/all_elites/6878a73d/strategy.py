from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for daily cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Trend Momentum: Volume-weighted conviction signal
    # EMA with 60-day window balances responsiveness and signal stability
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_conviction, 60)
    
    # 2. Overnight Gap: Captures information friction from non-trading hours
    # Mean-reversion on gaps often provides alpha independent of trend momentum
    gap = (open_price / close.shift(1)) - 1.0
    
    # 3. Volatility Dampener: Non-linear Parkinson range scaling
    # Power-2 transform targets idiosyncratic risk peaks to boost Martin Recency
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))
    
    # 4. Microstructure Reversion: Close-to-VWAP divergence
    # Acts as a hedge against momentum exhaustion; weighted to dampen signal spikes
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    
    # 5. Liquidity Penalty: 60-day Amihud-like proxy
    # Penalizes illiquidity over the same window used for membership filtering
    amihud = (ret.abs() / (panel['value'].unstack('secid') + 1e-6)).rolling(60).mean()
    liq_penalty = 1.0 / (1.0 + RANK(amihud))
    
    # 6. Combined Alpha Synthesis
    # Additive combination ensures independent factors contribute proportionally
    # Signals are scaled by volatility and liquidity gating to normalize tail outcomes
    raw_signal = (0.6 * RANK(trend) - 0.2 * RANK(gap) - 0.2 * RANK(micro_reversion)) * vol_gate * liq_penalty
    
    # 7. Final cross-sectional normalization
    # Using rank-uniform output to maintain consistency for the beta-neutral book
    return RANK(raw_signal)