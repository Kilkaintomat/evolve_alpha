from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SLOPE_T, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features: close prices, high/low for spread, FX for macro
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid').replace(0, np.nan)
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Corwin-Schultz spread proxy: 2-day high-low log-ratio
    # Used to measure liquidity risk; high spread implies higher transaction costs.
    log_hl = (np.log(h / l))**2
    spread = (log_hl + log_hl.shift(1)) / 4.0
    # Bounded liquidity adjustment: ZSCORE prevents outliers from dominating
    liquidity_adj = ZSCORE(1.0 / (spread + 1e-9))

    # 2. Momentum: 20-day slope to identify persistent trends
    mom = SLOPE_T(c, 20)

    # 3. Reversal: 5-day return component
    # Negatively ranked to capture short-term mean reversion in liquid names
    ret_5d = (c / SHIFT(c, 5)) - 1.0
    reversal = -1.0 * RANK(ret_5d)

    # 4. Macro-Conditioning: FX-regime alpha via USDRUB 60-day slope
    # Tilts the momentum factor based on currency trend regimes
    fx_trend = SLOPE_T(usdrub, 60)

    # 5. Raw Signal Assembly
    # Multi-factor combination: trend * liquidity * macro + short-term reversal
    # Added reversal to improve responsiveness to MOEX microstructure frictions
    base_momentum = RANK(mom * (1.0 + fx_trend))
    raw_signal = (base_momentum * liquidity_adj) + reversal

    # 6. Smoothing: Apply DECAYLINEAR to reduce turnover
    # Reduced window to 10 bars (from 20) to better match the signal's information horizon
    return DECAYLINEAR(raw_signal, 10)