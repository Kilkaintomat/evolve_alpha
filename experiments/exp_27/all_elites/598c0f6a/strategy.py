from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack basic components to work in cross-sectional space
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (high/low ratio)
    # This captures liquidity and intraday volatility more effectively than raw returns.
    # Using a 20-day rolling mean to reduce noise and provide a stable base.
    hl_ratio = (high / low) - 1
    volatility_proxy = EMA(hl_ratio, 20)

    # 2. Macro conditioning: USDRUB trend (10-day momentum)
    # Captures regime-specific sensitivity which is crucial for MOEX liquidity.
    usdrub_trend = (usdrub / SHIFT(usdrub, 10)) - 1

    # 3. Combine microstructure and macro signal
    # The interaction captures how liquidity spreads react to FX volatility.
    # We bias the factor towards names with high spread sensitivity during FX trends.
    raw_signal = volatility_proxy * (1 + usdrub_trend)

    # 4. Smoothing and cross-sectional normalization
    # EMA smoothing (60-day) ensures persistence and low signal turnover,
    # while ZSCORE ensures the factor is well-behaved for beta-neutral projection.
    smoothed_signal = EMA(raw_signal, 60)
    
    # Final cross-sectional ranking at each bar secures the signal against market-wide drift
    return ZSCORE(RANK(smoothed_signal))