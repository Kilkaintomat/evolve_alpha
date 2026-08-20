from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core market primitives
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday reversion potential against volume-weighted fair values
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Volatility regime filter: Parkinson/Realized ratio
    # Distinguish between high-noise and trend-driven volatility regimes
    parkinson = ((np.log(high) - np.log(low)) ** 2).rolling(20).mean().pow(0.5)
    realized_vol = ret.rolling(20).std()
    regime_filter = parkinson / (realized_vol + 1e-9)
    regime_dampener = 1.0 / (1.0 + ZSCORE(regime_filter).clip(0, 5))

    # 3. Liquidity conditioning: Normalized turnover
    # Longer 120-day window captures structural liquidity versus transitory noise
    adv_window = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv_window + 1e-6)

    # 4. Macro-conditional regime filter: Smoothed USDRUB trend
    # Uses trend sign to avoid over-amplifying signals during range-bound FX periods
    usdrub_trend = EMA((usdrub / usdrub.shift(1)) - 1.0, 20)
    macro_regime = np.sign(usdrub_trend)

    # 5. Signal Synthesis
    # Combining microstructure, liquidity, and regime filters
    # Macro regime acts as a directional anchor for the beta-neutral book
    raw_signal = (vwap_pressure * liq_norm) * regime_dampener * macro_regime

    # 6. Apply decay to reduce signal churn and stabilize turnover
    # Window set to 40 days to balance persistence and responsiveness per lineage feedback
    decayed_signal = DECAYLINEAR(raw_signal, 40)

    # 7. Final Ranking: ensuring cross-sectional neutrality for projection
    return ZSCORE(RANK(decayed_signal))