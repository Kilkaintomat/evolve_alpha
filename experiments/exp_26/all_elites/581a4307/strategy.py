from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market primitives extraction
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    brent = panel['brent'].unstack('secid')  # Macro context: brent oil price

    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
    # Measures intraday mean-reversion potential against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Parkinson Volatility: Intraday range volatility proxy
    # Normalized cross-sectionally to ensure the dampener is scale-invariant
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    vol_dampener = ZSCORE(1.0 / (1.0 + parkinson.pow(0.5)))

    # 3. Liquidity conditioning: normalize by rolling average turnover
    # Use 120-day ADV to distinguish structural liquidity stability
    adv_window = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv_window + 1e-6)

    # 4. Macro-conditional Multiplier: Capture brent oil price regime
    # Scaling the signal by recent brent price trend to capture sector-specific macro sensitivity
    brent_trend = (brent / brent.shift(20)) - 1.0

    # 5. Signal Synthesis: Combine pressure, liquidity, volatility, and macro-multiplier
    # Multiplicative structure allows for interaction between regime and micro-structure
    raw_signal = (vwap_pressure * liq_norm) * vol_dampener * brent_trend

    # 6. Apply decay to reduce signal churn and stabilize turnover
    # Increased window to 55 days to lower trade costs and improve structural persistence
    decayed_signal = DECAYLINEAR(raw_signal, 55)

    # 7. Final Ranking: ZSCORE and RANK ensure cross-sectional neutrality for B2 projection
    return ZSCORE(RANK(decayed_signal))