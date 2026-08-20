from __future__ import annotations
import pandas as pd
from helper import ZSCORE, TS_SUM, SHIFT, TS_CORR, EMA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and liquidity metrics
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Price reversal: Mean reversion to 20-day average
    # Extended window to 20 to improve signal stability
    rev = (TS_SUM(c, 20) / 20.0 - c)

    # 2. Liquidity/Volume-pressure: Correlation between price and VWAP
    # Using a 120-day window to reduce noise and improve persistence
    liquidity_pressure = TS_CORR(c, vw, 120)

    # 3. Z-Score normalization to prevent component dominance
    # Both legs are scaled to unit variance, balancing their contribution
    leg1 = ZSCORE(rev)
    leg2 = ZSCORE(liquidity_pressure)

    # 4. Integrate macro-conditioning: USDRUB trend influence
    # Captures regime shifts by multiplying with the sign of the 20-day USDRUB change
    macro_weight = SIGN(usdrub - SHIFT(usdrub, 20))

    # 5. Smoothing and combine: EMA to ensure low turnover
    # Span=60 significantly limits high-frequency noise and turnover costs
    factor = EMA(leg1 + leg2, 60) * macro_weight

    return factor