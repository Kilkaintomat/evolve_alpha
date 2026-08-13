from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market primitives for cross-sectional calculation and signal synthesis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Structural Trend Momentum: 180-day decay for stable persistence with lower churn
    # Using volume-conviction to filter out low-intensity price movements
    vol_conviction = EMA(vol, 180) / (TS_MEAN(vol, 180) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 180)

    # 2. Overnight Gap: Capturing sentiment shift during non-trading hours, normalized
    gap_signal = (open_p / close_prev - 1.0) - (close / open_p - 1.0)

    # 3. Amihud-weighted Microstructure: Captures liquidity-adjusted price noise
    # Amihud measures price change per unit of turnover (illiquidity proxy)
    amihud = ret.abs() / (turnover + 1e-9)
    micro_reversion = -1.0 * (close / (vwap + 1e-9) - 1.0) * RANK(amihud)

    # 4. Volatility Gate: Non-linear Parkinson dampener with optimized exponent
    # Exponent 0.85 balances noise suppression and signal capacity
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(0.85))

    # 5. Macro-Regime Conditioning: Use USD trends to dampen signal in unstable FX regimes
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(usd_trend.abs().rolling(60).std())

    # 6. Signal Synthesis: Combined components with dynamic weighting
    # Synthesis emphasizes trend persistence and liquidity-adjusted reversion
    raw_signal = (0.5 * ZSCORE(trend) + 0.2 * ZSCORE(gap_signal) + 0.3 * ZSCORE(micro_reversion)) * vol_gate * macro_gate

    # 7. Output Final RANK for beta-neutral alignment
    return RANK(raw_signal)