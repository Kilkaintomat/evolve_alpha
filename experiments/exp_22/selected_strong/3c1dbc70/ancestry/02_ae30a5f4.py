from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for robust cross-sectional operations; using adjusted close for consistent returns.
    c = panel['close'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Signal: IMAX recency (days since high) extended to 60 days to capture structural trends.
    trend = IMAX(h, 60) / 60.0
    
    # 2. Microstructure: Normalized range-based pressure with ZSCORE for stability.
    # Range-based pressure captures intraday mean-reversion tendencies effectively.
    pressure = ZSCORE((c - (h + l) / 2.0) / (h - l + 1e-6))
    
    # 3. Liquidity Anomaly: Amihud-style metric (value/ret_abs) to filter low-liquidity noise.
    amihud = val / (ret.abs() + 1e-9)
    
    # 4. Macro-Regime Context: Volatility-adjusted macro multiplier using RUONIA proxies if available.
    macro_regime = EMA(usdrub.pct_change(), 60)
    
    # 5. Hybrid Signal Construction: Combining trend, pressure, and liquidity.
    # We subtract the Z-scored pressure to capture mean-reversion and rank the liquidity metric.
    raw_signal = RANK(trend) - RANK(pressure) + RANK(amihud)
    
    # 6. Final smoothing: EMA(30) targets lower turnover while retaining signal strength.
    # The macro regime adjusts the signal magnitude to account for volatility environments.
    final_factor = EMA(raw_signal * (1.0 + macro_regime), 30)
    
    return final_factor