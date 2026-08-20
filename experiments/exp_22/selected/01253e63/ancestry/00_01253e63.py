from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, SLOPE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend: Beta-residual style momentum conditioned by macro-regime
    # SLOPE_T captures the directionality better than raw return
    price_trend = SLOPE_T(c, 30)
    macro_trend = SLOPE_T(usdrub, 20)
    combined_trend = price_trend * RANK(macro_trend)

    # 2. Corwin-Schultz Spread: captures liquidity friction
    # Measures transaction cost; liquid names have lower spreads
    log_hl = (np.log(h / l))**2
    spread = (log_hl + log_hl.shift(1)) / 4.0
    # Inverse spread as a signal component (higher liquidity = better)
    liq_signal = RANK(1.0 / (spread + 1e-9))

    # 3. Volume-Price Conviction
    # Detects institutional buying/distribution using correlation
    conviction = RANK(CORR(v, ret, 20))

    # 4. Volatility Normalization: Rank-based dampener
    # Replaces ZSCORE with rank to robustify against cross-sectional outliers
    range_vol = EMA(h / l, 60)
    vol_dampener = RANK(range_vol)

    # 5. Composite Alpha
    # Combine trend, macro context, and liquidity friction
    raw_signal = (combined_trend * conviction) + liq_signal
    final_signal = raw_signal / (1.0 + vol_dampener)

    # 6. Final Ranking
    # Cross-sectional ordering pays in a long-only book
    return RANK(final_signal)