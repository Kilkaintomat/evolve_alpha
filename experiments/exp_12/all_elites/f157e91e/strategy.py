from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MAX, TS_MIN, TS_MEAN, DECAYLINEAR, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # -----------------------------------------------------
    # 1. Dividend Seasonality Component (Parent 1 modified)
    # -----------------------------------------------------
    div = panel["dividend"].unstack("secid").fillna(0.0)   # raw dividends per share
    close = panel["close"].unstack("secid")                # raw close prices
    dy = div / close                                       # daily raw dividend yield

    # Cross-sectionally rank dividend yields first to remove scale bias across different years/regimes
    dy_rank = RANK(dy)

    parts = []
    for m in range(1, 13):
        # Filter days belonging to month m across all years
        sub_m = dy_rank[dy_rank.index.month == m]
        # Compute rolling sum over past 4 years (approx 84 month-m trading sessions), lagged by 22 days to avoid lookahead
        hist_m = sub_m.rolling(84, min_periods=21).sum().shift(22)
        parts.append(hist_m)

    # Re-assemble the chronological time series
    season = pd.concat(parts).sort_index()
    # Fill initial NaNs to preserve coverage early in the history
    season = season.ffill().fillna(0.0)

    # -----------------------------------------------------
    # 2. Volume-Adjusted Corwin-Schultz (Parent 2 modified)
    # -----------------------------------------------------
    hi = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    vol = panel["volume"].unstack("secid")

    hl = hi / lo
    lr = np.log(hl.where(hl > 0))
    beta = lr ** 2 + lr.shift(1) ** 2

    # Two-day range calculation
    hl2 = TS_MAX(hi, 2) / TS_MIN(lo, 2)
    gamma = np.log(hl2.where(hl2 > 0)) ** 2

    # Corwin-Schultz constant factor
    k = 3.0 - 2.0 * np.sqrt(2.0)
    alpha = (np.sqrt(2.0 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
    spread = 2.0 * (np.exp(alpha) - 1.0) / (np.exp(alpha) + 1.0)
    spread = spread.replace([np.inf, -np.inf], np.nan).clip(lower=0.0)

    # Adjust raw spread by rolling volume to isolate true illiquidity
    # We smooth spread over 63 days (approx 3 months) to capture slow structural shifts
    smooth_spread = TS_MEAN(spread, 63)
    smooth_vol = TS_MEAN(vol, 63)
    illiquidity = smooth_spread / LOG(smooth_vol.where(smooth_vol > 1.0))

    # -----------------------------------------------------
    # 3. Approach Synthesis & Turnover Reduction
    # -----------------------------------------------------
    # Dividend season is a positive predictor (higher historical payouts = higher rank)
    # Illiquidity/Spread is a negative predictor (reversing the sign based on Parent 2's negative IC)
    composite_signal = RANK(season) - RANK(illiquidity)

    # Apply a 60-day linear decay filter to smooth out daily transitions and control turnover costs
    smoothed_signal = DECAYLINEAR(composite_signal, 60)

    return RANK(smoothed_signal)