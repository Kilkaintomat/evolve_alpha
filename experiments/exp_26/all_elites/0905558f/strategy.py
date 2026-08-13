from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Trend Momentum: 240-day DECAYLINEAR to improve persistence and reduce churning.
    # Volume-weighted returns improve conviction, focusing on higher liquidity trades.
    vol_baseline = DECAYLINEAR(vol, 60)
    trend = DECAYLINEAR(ret * (vol / (vol_baseline + 1e-9)), 240)

    # 2. Volatility and Liquidity Gating: Parkinson range and Amihud-based liquidity dampener.
    # Parkinson range captures intraday noise; Amihud ensures we only trade liquid names.
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    amihud = (ret.abs() / (value + 1e-6)).rolling(60).mean()
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) + RANK(amihud))

    # 3. Microstructure Filter: Close-to-VWAP divergence.
    # Provides counter-momentum hedge during rapid price exhaustion phases.
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Macro-Regime Tilt: Brent trend conditioning.
    # Aligns the signal with energy-sector macro regimes to improve overall book stability.
    macro_trend = brent.diff(60).rolling(60).mean()
    macro_tilt = np.sign(macro_trend)

    # 5. Signal Synthesis: Combine normalized components.
    # ZSCORE keeps the distribution scale-invariant for cross-sectional ranking.
    raw_signal = (0.7 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion)) * vol_liq_gate * (1.0 + 0.1 * macro_tilt)

    # 6. Final Ranking for Beta-Neutral book execution.
    # RANK ensures a neutral cross-sectional distribution, critical for robust alpha.
    return RANK(raw_signal)