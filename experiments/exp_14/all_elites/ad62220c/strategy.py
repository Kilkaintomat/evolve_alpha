from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw and adjusted price, volume, and turnover fields from the panel
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    open_p = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Derive adjustment ratio to construct an synthetic adjusted open price
    # This prevents artificial overnight gaps on stock split/dividend ex-dates
    adj_ratio = adj_close / close.replace(0, np.nan)
    adj_open = open_p * adj_ratio
    
    # 3. Calculate adjusted intraday VWAP pressure
    # Close-to-VWAP ratio represents institutional execution direction within the day
    # We apply the adjustment ratio to vwap to align scales accurately
    adj_vwap = vwap * adj_ratio
    vwap_pressure = adj_close / adj_vwap.replace(0, np.nan) - 1.0
    
    # 4. Calculate scale-invariant overnight sentiment gap using adjusted log prices
    # Catures the market opening reaction before local continuous trading begins
    prev_adj_close = SHIFT(adj_close, 1)
    overnight_gap = LOG(adj_open) - LOG(prev_adj_close.replace(0, np.nan))
    
    # 5. Measure robust price volatility on adjusted returns over a 42-day window
    # Used as a risk-denominator to down-weight high-beta speculative names
    volatility = TS_STD(adj_close.pct_change(), 42)
    
    # 6. Combine the intraday VWAP pressure and overnight gap, normalized by risk
    # Standardizing the components via ZSCORE prior to addition prevents scale domination
    combined_pressure = (ZSCORE(vwap_pressure) + ZSCORE(overnight_gap)) / volatility.replace(0, np.nan)
    
    # 7. Compute the volume surge indicator (5-day over 42-day average turnover ratio)
    # This isolates short-term liquidity/attention spikes relative to baseline liquidity
    turnover_surge = TS_MEAN(turnover, 5) / TS_MEAN(turnover, 42).replace(0, np.nan)
    
    # 8. Intersect flow pressure with liquidity surge
    # Conditioning the signal ensures we trade with maximum size when volume confirms institutional pressure
    conditioned_signal = combined_pressure * turnover_surge
    
    # 9. Apply cross-sectional RANK to map to a uniform long-short ranking
    rank_signal = RANK(conditioned_signal)
    
    # 10. Dampen signal turnover using a 21-day EMA filter
    # Slower signals survive RUONIA + 2% carry costs easily, minimizing transaction fee erosion
    final_signal = EMA(rank_signal, 21)
    
    return final_signal