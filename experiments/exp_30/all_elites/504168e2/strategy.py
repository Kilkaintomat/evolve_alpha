from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack to wide format (begin x secid)
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight Reversal: Captures the overnight gap decay behavior
    # Using close-to-open return as a proxy for overnight sentiment reversal
    overnight_ret = (open_p - close.shift(1)) / close.shift(1)
    
    # 2. Intraday Liquidity Reversal: VWAP to Close ratio
    # Stocks drifting away from their VWAP tend to mean-revert in the short term
    vwap_reversal = (vwap - close) / close
    
    # 3. Macro-Conditioned Trend: Neutralize sensitivity to market returns
    # Smooth out the raw returns to look for stock-specific momentum relative to IMOEX
    mkt_beta_adj = TS_MEAN(mkt_ret, 20)
    
    # Combine signals: weight factors to emphasize structural anomaly over noise
    # Negative sign on reversal captures the mean-reversion characteristic
    raw_alpha = -0.5 * ZSCORE(overnight_ret) + 1.0 * ZSCORE(vwap_reversal) - 0.2 * ZSCORE(mkt_beta_adj)
    
    # 4. Smoothing to reduce turnover: Use decay linear to favor recent data but persist signal
    # This addresses the high turnover penalty observed in historical metrics
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # Return the cross-sectionally normalized factor
    return ZSCORE(smoothed_alpha)