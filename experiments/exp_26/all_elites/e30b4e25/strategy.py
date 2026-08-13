from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market primitives
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: 252-day decay for stable institutional persistence
    # Using volume conviction to filter noise-driven trend signals
    vol_smooth = EMA(vol, 60)
    vol_conv = vol / (vol_smooth + 1e-9)
    trend = DECAYLINEAR(ret * vol_conv, 252)

    # 2. Liquidity-Aware Reversal: Amihud-weighted Close-to-VWAP divergence
    # Captures mean reversion while suppressing illiquid, high-cost names
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    amihud = (ret.abs() / (turnover + 1e-9)).rolling(60).mean()
    rev_signal = micro_reversion * (1.0 / (1.0 + RANK(amihud)))

    # 3. Dynamic Volatility Gate: Parkinson range dampener
    # Non-linear power gating suppresses high-idiosyncratic-risk regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 4. Signal Synthesis: Combine trend with liquidity-aware reversal
    # Weights are balanced for low-churn, beta-neutral cross-sectional stability
    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(rev_signal)) * vol_gate

    # Final Rank output for cross-sectional stability
    return RANK(raw_signal)