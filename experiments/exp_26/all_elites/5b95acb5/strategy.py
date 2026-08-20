from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for daily processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: 252-day DECAYLINEAR for high signal persistence
    # Volume-weighted to prioritize high-conviction institutional moves over noise
    vol_ratio = vol / (EMA(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_ratio, 252)

    # 2. Regime-Aware Volatility Gate: Parkinson range dampener
    # 60-day window to capture more responsive volatility regimes than the original 120-day
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 3. Dual-Window Liquidity Gate: Prioritize names with improving relative liquidity
    # Compares short-term trend in turnover against long-term baseline
    liq_regime = EMA(turnover, 60) / (EMA(turnover, 252) + 1e-9)
    liq_gate = RANK(liq_regime)

    # 4. Structural Reversion: Close-to-VWAP divergence
    # Captures mean-reversion around the institutional execution average
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Signal Synthesis: Combine trend with mean-reversion and apply gates
    # RANK ensures robustness against cross-sectional outliers; gates filter out high-vol/illiquid names
    raw_signal = (RANK(trend) - (0.5 * RANK(micro_reversion))) * vol_gate * liq_gate

    # Return final ranked output for beta-neutral execution
    return RANK(raw_signal)