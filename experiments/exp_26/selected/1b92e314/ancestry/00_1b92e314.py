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
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure Signal: Combining overnight gaps with VWAP pressure
    # Captured multi-scale mean reversion signals for better alpha capture
    overnight_gap = (open_px / close.shift(1)) - 1.0
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    raw_micro = ZSCORE(overnight_gap) + ZSCORE(vwap_pressure)

    # 2. Parkinson Volatility Dampener
    # Added to normalize signal intensity based on daily price range dispersion
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 3. Liquidity conditioning: Normalized turnover
    # Using 60-day mean to capture local microstructure liquidity constraints
    adv_window = TS_MEAN(vol, 60)
    liq_norm = turnover / (adv_window + 1e-6)

    # 4. Macro-conditional multiplier: USDRUB and BRENT trends
    # Anchoring to both currency and oil price regimes for beta-neutral stabilization
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    brent_trend = (brent / brent.shift(20)) - 1.0
    macro_multiplier = 1.0 + (usdrub_trend - brent_trend)

    # 5. Signal Synthesis: Combine microstructure, volatility, liquidity, and macro coupling
    raw_signal = (raw_micro * liq_norm * vol_dampener) * macro_multiplier

    # 6. Apply decay: Reduced to 30 days to improve responsiveness and address martin_recency
    # Faster exit from stressed regimes improves consistent performance across segments
    decayed_signal = DECAYLINEAR(raw_signal, 30)

    # 7. Final Ranking: Cross-sectional ZSCORE to stabilize input for projection
    return ZSCORE(RANK(decayed_signal))