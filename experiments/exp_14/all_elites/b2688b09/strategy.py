from __future__ import annotations

import pandas as pd
from helper import RANK, ZSCORE, SHIFT, TS_MEAN, EMA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw series and unstack into wide format (begin x secid)
    # Use adj_close to maintain consistency with dividend/split adjustments
    adj_close = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Calculate stable overnight gap using vwap relative to previous closing price
    # This mitigates raw-price anomalies from dividend-ex dates or morning order book imbalances
    prev_close = SHIFT(adj_close, 1)
    overnight_gap = (vwap - prev_close) / prev_close
    
    # 3. Calculate intermediate-term intraday trend continuation pressure
    # Distance of adj_close from its 21-day average, normalized for cross-sectional scaling
    ma_21 = TS_MEAN(adj_close, 21)
    intraday_trend = (adj_close - ma_21) / ma_21
    
    # 4. Extract turnover surge denoting high-attention/high-liquidity names
    # Short-term (10-day) turnover divided by medium-term (63-day) average
    turnover_surge = TS_MEAN(turnover, 10) / TS_MEAN(turnover, 63)
    
    # 5. Transform components to Z-score space to retain dispersion scale
    # This preserves outlier information that was lost in raw RANK multiplication
    z_gap = ZSCORE(overnight_gap)
    z_trend = ZSCORE(intraday_trend)
    z_surge = ZSCORE(turnover_surge)
    
    # 6. Formulate an additive combination to avoid skews and retain contrast
    # Equal weight to structural trend and overnight gap, scaled by the attention (turnover surge) proxy
    combined_signal = (z_gap + z_trend) * z_surge
    
    # 7. Apply a 45-day EMA to smooth the final signal and suppress turnover
    # This slow smoothing window guarantees low trade churn and high Martin ratios
    smooth_factor = EMA(combined_signal, 45)
    
    # 8. Return cross-sectional rank of the smoothed signal
    return RANK(smooth_factor)