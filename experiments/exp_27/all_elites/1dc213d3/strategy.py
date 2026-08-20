from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity data for mechanism construction
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate volume-weighted price deviation (a liquidity pressure proxy)
    # Close relative to VWAP identifies short-term micro-structure imbalances
    price_pressure = c / (vwap + 1e-6) - 1

    # Incorporate macro regime signal: USDRUB trend (60-day delta)
    # Normalizing with USDRUB provides a macro-conditional bias to the anomaly
    macro_trend = (usdrub - usdrub.shift(60)) / (usdrub + 1e-6)
    
    # Combine price pressure with macro signal using a decay-weighted persistence
    # 60-day decay ensures low turnover and captures long-term structural trends
    raw_signal = DECAYLINEAR(price_pressure * macro_trend, 60)

    # Rank across cross-section to ensure beta-neutral robustness and fill liquidity constraints
    # ZSCORE transforms the signal into a well-behaved distribution for projection
    return ZSCORE(RANK(raw_signal))