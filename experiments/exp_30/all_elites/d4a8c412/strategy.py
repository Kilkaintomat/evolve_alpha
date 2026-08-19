from __future__ import annotations
import pandas as pd
from helper import ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Liquidity-macro interaction: 
    # Amihud Illiquidity = |return| / ruble_turnover
    # Captured as a signal of structural friction.
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Compute Amihud proxy: rolling 60-bar median of daily illiquidity
    # Higher values imply structural difficulty in trading, often compensated by risk premium
    illiquidity = (ret.abs() / (val + 1e-6)).rolling(60).median()
    
    # Macro-conditioning: Trend of USDRUB over 60 bars
    # Captures regime shifts that impact liquidity-demanding stocks
    usdrub = panel['usdrub'].unstack('secid').mean(axis=1)
    fx_trend = usdrub.pct_change(20).rolling(60).mean()
    
    # Interact illiquidity with FX trend to form a macro-aware liquidity factor
    # We use a combined effect to identify stocks that are structurally illiquid during
    # periods of macro uncertainty.
    factor = illiquidity.mul(fx_trend, axis=0)
    
    # Rank cross-sectionally to ensure robust, beta-neutral-friendly ordering
    return ZSCORE(factor)