from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic pricing data to compute microstructure and momentum
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    
    # Liquidity-adjusted momentum: capture structural trend strength
    # Using a 20-day horizon for trend
    ret = adj_c.pct_change(fill_method=None)
    mom = EMA(ret, 20)
    
    # Corwin-Schultz spread proxy: use high/low ratio for liquidity measure
    # Higher range relative to price often indicates wider spreads/higher risk
    spread = (h / l).rolling(5).mean()
    
    # Combine momentum with microstructure spread
    # We look for stocks where momentum is high but microstructure spread is narrowing
    # Normalizing via ZSCORE ensures cross-sectional tail information is retained
    signal = ZSCORE(mom) - ZSCORE(spread)
    
    # Apply EMA to smooth the signal and reduce turnover
    # This prevents the signal from reacting too sharply to daily microstructure noise
    smoothed_signal = EMA(signal, 10)
    
    # Final ranking for stable book construction
    return RANK(smoothed_signal)