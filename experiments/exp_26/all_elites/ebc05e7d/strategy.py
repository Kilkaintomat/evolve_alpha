from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Structural Trend Momentum: 180-day decay for stable persistence
    # Volume-conviction filter suppresses low-conviction noise
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 180) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 180)

    # 2. Amihud-Liquidity Reversion: Interaction of price-vwap divergence with liquidity risk
    # Amihud measures price change per unit of turnover (illiquidity proxy)
    amihud = ret.abs() / (turnover + 1e-9)
    # Use rank of amihud to identify assets where price-vwap divergence is most meaningful
    micro_reversion = -1.0 * (close / (vwap + 1e-9) - 1.0) * RANK(amihud)

    # 3. Volatility Gate: Parkinson dampener to suppress high-volatility noise
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(1.0))

    # 4. Macro-Gate: USDRUB trend to scale signals during relative FX stability
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(usd_trend.abs().rolling(60).std())

    # 5. Signal Synthesis: Emphasize 180-day trend to reduce churn (High turnover parent fix)
    # Shifted weights away from short-term gap signals which caused excessive turnover
    raw_signal = (0.7 * ZSCORE(trend) + 0.3 * ZSCORE(micro_reversion)) * vol_gate * macro_gate

    # 6. Final Ranking: Cross-sectional rank with short EMA to ensure steady execution
    return RANK(EMA(raw_signal, 3))