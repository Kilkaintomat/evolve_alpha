from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price/volume primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Trend Momentum: 180-day DECAYLINEAR for persistent signal
    # Using volume-weighted conviction to filter for high-quality momentum
    vol_baseline = DECAYLINEAR(vol, 60)
    trend = DECAYLINEAR(ret * (vol / (vol_baseline + 1e-9)), 180)

    # 2. Path Quality: Parkinson range variance for idiosyncratic noise filtering
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 3. Macro-Regime Tilt: Energy price trend interaction
    # Provides regime-aware alpha that adapts to broader energy market shifts
    macro_trend = brent.diff(60).rolling(60).mean()
    macro_tilt = np.sign(macro_trend)

    # 4. Liquidity Indicator: Corwin-Schultz proxy using high-low ratios
    # Captures periods of drying liquidity that often precede trend reversals
    high_low_ratio = (np.log(high) - np.log(low)).rolling(20).mean()
    liq_gate = 1.0 / (1.0 + RANK(high_low_ratio))

    # 5. Overnight Edge: Capturing information diffusion outside trading hours
    overnight_gap = (open_p / close_prev) - 1.0
    gap_signal = ZSCORE(overnight_gap)

    # 6. Signal Synthesis: Combine trend, path-quality, macro, and liquidity
    # Removed micro_reversion for cleaner signal with lower turnover
    raw_signal = (0.7 * ZSCORE(trend) + 0.3 * gap_signal) * vol_gate * liq_gate * (1.0 + 0.2 * macro_tilt)

    # 7. Final Ranking for Beta-Neutral book execution
    # RANK ensures a neutral cross-sectional distribution for the harness
    return RANK(raw_signal)