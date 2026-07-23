from __future__ import annotations

import numpy as np
import pandas as pd

from helper import EMA, RANK, ZSCORE, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unpack basic structural prices
    px_close = panel["adj_close"].unstack("secid")
    px_open = panel["open"].unstack("secid")
    
    # 2. Medium-term trend momentum anchor (60 days for balanced response)
    trend_anchor = TS_MEAN(px_close, 60)
    trend_ratio = (px_close / trend_anchor.where(trend_anchor > 0)) - 1.0
    
    # 3. Overnight gap proxy to estimate liquidity demand and overnight information friction
    prev_close = SHIFT(px_close, 1)
    overnight_gap = (px_open / prev_close.where(prev_close > 0)) - 1.0
    
    # 4. Parkinson-style volatility proxy utilizing 15-day window for agile risk response
    hi = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    hl_ratio = hi / lo.where(lo > 0)
    log_range = np.log(hl_ratio.where(hl_ratio > 0))
    vol_proxy = TS_MEAN(log_range, 15)
    
    # 5. Overnight volatility proxy (15-day window)
    overnight_vol = TS_MEAN(np.abs(overnight_gap), 15)
    total_vol = vol_proxy + overnight_vol
    
    # 6. Bounded rank interaction: scale signals to prevent extreme tail outliers
    # High trend momentum associated with high overnight demand is favored
    trend_rank = ZSCORE(RANK(trend_ratio))
    gap_rank = ZSCORE(RANK(overnight_gap))
    vol_rank = ZSCORE(RANK(total_vol))
    
    # Interaction: Reward trend combined with overnight gap demand, penalize high volatility environments
    interaction_signal = (trend_rank * gap_rank) - 1.5 * vol_rank
    
    # 7. Apply 20-day EMA to balance low turnover and fresh alpha responsiveness
    smoothed_signal = EMA(interaction_signal, 20)
    
    # 8. Return final cross-sectional rank
    return RANK(smoothed_signal)