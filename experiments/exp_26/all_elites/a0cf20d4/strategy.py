from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_SUM, SHIFT, EMA, ZSCORE, RANK
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for analysis
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-conditioner: Use USDRUB trend (20-day return) to identify FX-sensitive regimes
    # This modulates the factor based on macro-risk
    usdrub_roc = (usdrub / SHIFT(usdrub, 20)) - 1
    macro_tilt = np.sign(usdrub_roc)

    # 2. Volume-weighted trend signal: Replace raw OHLC noise with liquidity-adjusted momentum
    # 30-day liquidity-adjusted trend to capture slow-moving diffusion
    delta = close - SHIFT(close, 1)
    vol_weight = turnover / (TS_SUM(turnover, 60) + 1e-12)
    trend = TS_SUM(delta * vol_weight, 30)

    # 3. Volatility suppression: Relative Parkinson range rank
    # Parkinson range captures intraday noise; cross-sectional rank makes it regime-invariant
    parkinson = (high / (low + 1e-12)).apply(lambda x: x.apply(lambda v: (v**2) / 4 / 0.693))
    vol_rank = RANK(parkinson.rolling(20).mean())

    # 4. Mechanism fusion: Momentum * Macro-Tilt / Volatility-Rank
    # We reward momentum that aligns with the macro-trend and penalize high-vol stocks
    raw_factor = (trend * macro_tilt) / (vol_rank + 0.1)

    # Apply EMA for turnover reduction (span=20 for longer-term persistence)
    # ZSCORE for cross-sectional stability
    smoothed = EMA(raw_factor, span=20)
    return ZSCORE(smoothed)