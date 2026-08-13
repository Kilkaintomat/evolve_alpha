from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core market primitives
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure Signal: Combining overnight gaps with VWAP pressure
    # Overnight gap captures mean reversion of overnight information
    overnight_gap = (open_px / close.shift(1)) - 1.0
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    # Combine microstructure signals to capture multi-scale mean reversion
    raw_micro = ZSCORE(overnight_gap) + ZSCORE(vwap_pressure)

    # 2. Liquidity conditioning: Normalized turnover
    # 120-day window captures structural turnover baseline
    adv_window = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv_window + 1e-6)

    # 3. Macro-conditional multiplier: USDRUB and BRENT trends
    # Anchoring to both currency and oil price regimes for better beta-neutral factor stability
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    brent_trend = (brent / brent.shift(20)) - 1.0
    macro_multiplier = 1.0 + (usdrub_trend - brent_trend)

    # 4. Signal Synthesis: Microstructure, liquidity, and macro coupling
    raw_signal = (raw_micro * liq_norm) * macro_multiplier

    # 5. Apply decay: Increased window to 60 days to reduce annual signal turnover
    # Lowering turnover saves execution costs for the beta-neutral book
    decayed_signal = DECAYLINEAR(raw_signal, 60)

    # 6. Final Ranking: Cross-sectional ZSCORE to stabilize input for projection
    return ZSCORE(RANK(decayed_signal))