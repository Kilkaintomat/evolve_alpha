from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide form (begin x secid) for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_lag = c.shift(1)

    # 1. Microstructure: VWAP divergence as a proxy for institutional price pressure
    # Close relative to VWAP measures if recent buying/selling exhausted liquidity
    pressure = (c / v.replace(0, 1e-9)) - 1

    # 2. Reversal: Overnight gap mean-reversion
    # Bet against the gap between yesterday close and today open to capture liquidity fill
    gap_rev = -((o / c_lag.replace(0, 1e-9)) - 1)

    # 3. Noise Filter: Parkinson range volatility (High/Low ratio)
    # Normalizing by Parkinson range dampens signal during high-volatility/low-confidence periods
    parkinson_vol = (h / l.replace(0, 1e-9)).rolling(20).mean()

    # 4. Composite signal generation
    # Combine pressure and gap reversal, then scale by inverse volatility to handle noise
    raw_signal = (pressure + gap_rev) / (parkinson_vol.replace(0, 1e-9) + 1e-9)

    # 5. Temporal Smoothing: DECAYLINEAR(60) to reduce signal churn
    # A 60-bar window provides enough persistence to survive T+1 execution lag
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 6. Final Ranking: ZSCORE to generate cross-sectional ordinal targets for the long-only book
    return ZSCORE(smoothed_signal)