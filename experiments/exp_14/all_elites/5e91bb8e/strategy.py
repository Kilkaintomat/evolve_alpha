from __future__ import annotations

import pandas as pd
from helper import RANK, SHIFT, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw series and unstack into wide format (begin x secid)
    # Use adj_close to maintain consistency with dividend/split adjustments
    adj_close = panel["adj_close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    
    # 2. Calculate the overnight gap as a proxy for overnight demand / capital flows
    # Gap = (Open_t - Close_t-1) / Close_t-1
    prev_close = SHIFT(adj_close, 1)
    overnight_gap = (open_px - prev_close) / prev_close
    
    # 3. Calculate an intraday trend representing the continuation pressure
    # We use distance of close from its 21-day average, normalized by the same average
    ma_21 = TS_MEAN(adj_close, 21)
    intraday_trend = (adj_close - ma_21) / ma_21
    
    # 4. Extract turnover surge to weight our signal towards high-attention names
    # Short-term (10-day) turnover divided by medium-term (63-day) average
    turnover = panel["turnover"].unstack("secid")
    turnover_surge = TS_MEAN(turnover, 10) / TS_MEAN(turnover, 63)
    
    # 5. Transform all signals to bounded rank space [0, 1] to prevent outlier distortion
    # This directly addresses the interaction instability from Parent 1
    rank_gap = RANK(overnight_gap)
    rank_trend = RANK(intraday_trend)
    rank_surge = RANK(turnover_surge)
    
    # 6. Formulate clean multi-interactive factor
    # Favor stocks with positive overnight demand and robust trend, magnified by volume/turnover surge
    combined_interaction = rank_gap * rank_trend * rank_surge
    
    # 7. Apply a 40-day EMA to smooth the factor and suppress portfolio churn
    # This moderate window preserves alpha timeliness while guaranteeing low turnover
    smooth_factor = EMA(combined_interaction, 40)
    
    # 8. Return cross-sectional rank of the smoothed signal
    return RANK(smooth_factor)