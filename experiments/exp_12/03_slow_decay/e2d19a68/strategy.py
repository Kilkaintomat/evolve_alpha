from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, EMA, SHIFT, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic matrices
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    open_p = panel["open"].unstack("secid")
    close_p = panel["close"].unstack("secid")

    # 1. Overnight gap logic to introduce an independent intraday/overnight mechanism
    # We measure if the market opens higher than the previous day's close
    prev_close = SHIFT(close_p, 1)
    overnight_gap = open_p / prev_close.where(prev_close > 0) - 1.0
    # Smooth the overnight gap sign over a 21-day window to capture persistent sentiment regimes
    gap_regime = TS_MEAN(SIGN(overnight_gap), 21)

    # 2. Robust, smoothed volume conditioning
    # Use a long-term volume baseline to normalize current volume activity
    long_vol_ma = TS_MEAN(volume, 120)
    raw_vol_surge = volume / long_vol_ma.where(long_vol_ma > 0)
    # Transform to cross-sectional ranks to eliminate extreme outliers
    ranked_vol_surge = RANK(raw_vol_surge)
    # Smooth the ranked volume surges with an EMA to suppress high-frequency noise and lower turnover
    smooth_vol_surge = EMA(ranked_vol_surge, 10)

    blend = None
    # Multi-horizon robust trend horizons matching the slow execution requirements
    horizons = (60, 90, 120, 180, 250)

    # 3. Calculate trend agreement combined with volume and overnight gap filters
    for lag in horizons:
        vwap_ma = TS_MEAN(vwap, lag)
        # Deviation of the volume-weighted average price from its trailing trend baseline
        trend_dev = vwap / vwap_ma.where(vwap_ma > 0) - 1.0

        # Condition trend deviations using both the smoothed volume surge and overnight regimes
        conditioned_signal = trend_dev * smooth_vol_surge * gap_regime

        # Cross-sectional rank of the conditioned signal
        sig_rank = RANK(conditioned_signal)

        # Aggregate across horizons
        blend = sig_rank if blend is None else blend + sig_rank

    # Return the average rank across all horizons
    return blend / float(len(horizons))