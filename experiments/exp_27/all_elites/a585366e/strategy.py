from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SCALE, SHIFT, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    fx_trend = panel['usdrub'].unstack('secid')

    # 1. Capture intraday price pressure (Close vs VWAP)
    # This measures whether price is being pushed above or below the average execution price
    price_pressure = (c / vwap) - 1

    # 2. Capture overnight gap (Open vs Previous Close)
    # This captures overnight information processing and gap reversals
    overnight_gap = (o / prev_c) - 1

    # 3. Combine with a macro-regime filter
    # We use the SIGN of the FX trend as a directional multiplier for the alpha
    # This forces the factor to bias towards momentum regimes defined by FX
    macro_bias = SIGN(EMA(fx_trend.pct_change(20), 20))
    alpha = (price_pressure + overnight_gap) * macro_bias

    # 4. Apply smoothing to reduce signal churn
    # A 5-day EMA significantly reduces the turnover that penalizes the fitness
    smoothed_alpha = EMA(alpha, 5)

    # 5. Cross-sectional normalization
    # ZSCORE and SCALE ensure that the signal is consistent across the universe
    # and ready for the book projection process
    return SCALE(ZSCORE(smoothed_alpha))