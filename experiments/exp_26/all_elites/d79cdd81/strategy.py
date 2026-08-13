from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and liquidity data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    value = panel['value'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure component: Amihud-style illiquidity (abs return / volume)
    # Captures price impact per unit of volume; high values suggest sensitivity
    ret = close / close.shift(1) - 1
    amihud = ret.abs() / (volume + 1e-9)
    liquidity_signal = -ZSCORE(TS_MEAN(amihud, 20))
    
    # 2. Intraday gap analysis (Open-to-Close reversal)
    # Captures mean reversion of overnight sentiment gaps
    intraday_gap = (close - open_p) / (open_p + 1e-9)
    gap_reversal = -ZSCORE(intraday_gap)
    
    # 3. Liquidity-weighted momentum for stability
    # Use turnover ratio vs 60d average to identify active interest
    avg_turnover = TS_MEAN(value, 60)
    turnover_ratio = value / (avg_turnover + 1e-9)
    
    # Combine microstructure and reversal signals
    # Smooth with EMA(10) to control signal churn and maintain low turnover costs
    raw_alpha = (liquidity_signal + gap_reversal) * turnover_ratio
    return ZSCORE(EMA(raw_alpha, 10))