from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, SHIFT, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw prices, vwap, and ruble trade value avoiding future look-ahead
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    px = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    
    # 2. Intraday VWAP pressure: close relative to volume-weighted average price
    # Measures institutional accumulation or distribution pressure within the day
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 3. Overnight sentiment gap: captures market reaction to overnight news
    prev_close = SHIFT(close, 1)
    overnight_gap = (open_p - prev_close) / prev_close.replace(0, np.nan)
    
    # 4. Intraday range position scaled by a robust 63-day standard deviation
    # Re-scaled window to 63 days to match medium-term price regimes
    vol_ref = TS_STD(close, 63).replace(0, np.nan)
    intraday_range_pos = (close - open_p) / vol_ref
    
    # 5. Combine the three normalized price-pressure vectors
    price_pressure = ZSCORE(vwap_pressure) + ZSCORE(overnight_gap) + ZSCORE(intraday_range_pos)
    
    # 6. Ruble value surge: short-term volume activity to medium-term baseline
    # Cross-sectionally normalized (ZSCORE) to prevent outliers from dominating
    val_surge_raw = TS_MEAN(val, 5) / TS_MEAN(val, 63).replace(0, np.nan)
    val_surge = ZSCORE(val_surge_raw)
    
    # 7. Trend classifier: positive if asset is in an upward trajectory over 10 days
    trend_sign = SIGN(DELTA(px, 10))
    
    # 8. Unify price pressure with trend-conditioned ruble value surge
    # Accumulation is verified when price pressure aligns with trend-supported value spikes
    unified_raw_signal = price_pressure * (1.0 + trend_sign * val_surge)
    
    # 9. Apply EMA on raw signal FIRST (preserves time-series relationships prior to ranking)
    # Slower signals survive RUONIA + 2% carry costs easily
    smoothed_raw = EMA(unified_raw_signal, 21)
    
    # 10. Rank cross-sectionally to obtain balanced, outlier-resistant long weights
    final_signal = RANK(smoothed_raw)
    
    return final_signal