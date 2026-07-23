from __future__ import annotations

import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack primary variables to obtain wide-format data (dates x assets)
    ret = panel["ret"].unstack("secid")
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # 2. Smooth returns to reduce micro-noise before calculating trend metrics
    # DECAYLINEAR (63) yields a smooth, fast-reacting return series
    smooth_ret_medium = DECAYLINEAR(ret, 63)
    smooth_ret_long = DECAYLINEAR(ret, 126)

    # 3. Calculate multi-window Sharpe-like trend quality ratios
    # 63-day medium-term trend quality
    trend_63 = TS_MEAN(smooth_ret_medium, 63) / (TS_STD(smooth_ret_medium, 63) + 1e-5)
    # 252-day long-term trend quality
    trend_252 = TS_MEAN(smooth_ret_long, 252) / (TS_STD(smooth_ret_long, 252) + 1e-5)

    # 4. Compute Volume Conditioning multipliers to capture institutional path quality
    # VWAP pressure: ratio of Close to VWAP represents intraday price execution pressure
    vwap_ratio = close / (vwap + 1e-5)
    # Volume turnover ratio: 21-day average turnover relative to 126-day average turnover
    turnover_ratio = TS_MEAN(turnover, 21) / (TS_MEAN(turnover, 126) + 1e-5)

    # 5. Blend the components into a volume-conditioned trend quality indicator
    # We additively combine the medium and long-term trends, then weight by vwap ratio and turnover
    blended_trend = 0.6 * ZSCORE(trend_252) + 0.4 * ZSCORE(trend_63)
    conditioned_signal = blended_trend * ZSCORE(vwap_ratio) * ZSCORE(turnover_ratio)

    # 6. Apply final slow DECAYLINEAR smoothing (63 days) to suppress portfolio churn and transaction drag
    smoothed_factor = DECAYLINEAR(conditioned_signal, 63)

    # 7. Return cross-sectional rank of the smoothed signal
    return RANK(smoothed_factor)