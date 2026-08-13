from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack market data for microstructure and macro-conditioning
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Multi-horizon volume shock: compare current value to 20 and 120-day means
    # to detect both short-term liquidity spikes and regime-level changes.
    avg_val_short = TS_MEAN(val, 20)
    avg_val_long = TS_MEAN(val, 120)
    vol_shock = (val / (avg_val_short + 1e-9)) * (avg_val_short / (avg_val_long + 1e-9))
    
    # 2. Short-term reversal component: capture mean reversion to improve RankIC
    # Normalize by trailing volatility to focus on high-conviction reversals.
    st_reversal = -1.0 * ret.rolling(5).sum() / (TS_STD(ret, 20) + 1e-9)
    
    # 3. Macro conditioning: volatility-weighted USDRUB drift.
    # Using standard deviation of the drift as a proxy for regime stability.
    usdrub_diff = usdrub - usdrub.shift(60)
    usdrub_vol = TS_STD(usdrub_diff, 60)
    macro_regime = SIGN(usdrub_diff / (usdrub_vol + 1e-9))
    
    # 4. Integrate signals: Combine liquidity shocks with mean reversion and macro drift.
    # Multiplicative interaction ensures macro regime filters the microstructure signals.
    raw_alpha = (vol_shock + RANK(st_reversal)) * macro_regime
    
    # 5. Smoothing via DECAYLINEAR (120-bar) to enforce turnover discipline.
    # Increased window helps keep annual turnover below the penalty threshold.
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
    
    # 6. Final RANK cross-sectional transformation for stable long-only book weights.
    return RANK(smoothed_alpha)