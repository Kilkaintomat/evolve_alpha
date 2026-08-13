from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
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
    brent = panel['brent'].unstack('secid')

    # 1. Trend Momentum: 252-day decay for maximal persistence
    vol_conviction = EMA(vol, 252) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Decomposition: Overnight gap vs Intraday performance
    gap_signal = ZSCORE((open_p / close_prev - 1.0) - (close / open_p - 1.0))

    # 3. Microstructure: Amihud illiquidity proxy to filter for liquidity risk
    amihud = (ret.abs() / (turnover + 1e-9)).rolling(60).mean()
    liq_filter = 1.0 - RANK(amihud)

    # 4. Volatility/Liquidity Gate
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Macro-Regime Conditioning: FX and Oil stability gates
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    oil_trend = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(usd_trend.abs().rolling(60).std() + oil_trend.abs().rolling(60).std())

    # 6. Microstructure Filter: Close-to-VWAP divergence
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 7. Signal Synthesis
    # Weighting components to balance trend, gap, and liquidity-weighted reversion
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * gap_signal - 0.3 * ZSCORE(micro_reversion)) * vol_liq_gate * liq_filter * macro_gate

    # Return final rank for beta-neutral execution
    return RANK(raw_signal)