from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core market primitives
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday reversion potential against volume-weighted fair values
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Parkinson Volatility: Intraday range proxy, rank-normalized
    # Normalized dampening prevents extreme volatility spikes from distorting the signal
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    vol_dampener = 1.0 / (1.0 + RANK(parkinson.pow(0.5)))

    # 3. Liquidity conditioning: Normalized turnover
    # Longer 120-day window captures structural liquidity versus transitory noise
    adv_window = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv_window + 1e-6)

    # 4. Macro-conditional multiplier: USDRUB trend
    # Adding exogenous regime information to anchor the beta-neutral book
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    macro_multiplier = 1.0 + usdrub_trend

    # 5. Signal Synthesis
    # Combining microstructure, liquidity, and macro-regime filters
    raw_signal = (vwap_pressure * liq_norm) * vol_dampener * macro_multiplier

    # 6. Apply decay to reduce signal churn and stabilize turnover
    # Window adjusted to 40 days to balance persistence and responsiveness
    decayed_signal = DECAYLINEAR(raw_signal, 40)

    # 7. Final Ranking: ensuring cross-sectional neutrality for projection
    return ZSCORE(RANK(decayed_signal))