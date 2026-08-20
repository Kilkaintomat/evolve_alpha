from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, TS_RANK
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract adjusted close, volume, and daily turnover as input features
    # adj_close provides the price signal for reversal, turnover represents liquidity friction
    adj_c = panel['adj_close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate short-term reversal: -1 * return over 5 days
    # This captures the microstructure mean-reversion effect
    ret_5 = (adj_c / SHIFT(adj_c, 5)) - 1
    reversal_signal = -1.0 * ret_5
    
    # Calculate relative turnover to identify liquidity-demanding events
    # We compare daily turnover to its own 60-day median
    turnover_median = turnover.rolling(window=60).median()
    rel_turnover = turnover / turnover_median
    
    # Combine the reversal signal with relative turnover
    # Abnormal volume (rel_turnover > 1) amplifies the reversal signal
    # This creates a signal that is stronger when liquidity is tight
    combined_signal = reversal_signal * rel_turnover
    
    # Apply cross-sectional ZSCORE to ensure the ranking is stable and relative
    # This mitigates the impact of volatility outliers across the 50-stock universe
    return ZSCORE(combined_signal)