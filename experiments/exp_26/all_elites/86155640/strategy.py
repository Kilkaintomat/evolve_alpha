from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    close_prev = close.shift(1)
    open_price = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight Gap: Capture information friction from non-trading hours
    gap = (open_price / close_prev) - 1.0

    # 2. Trend Momentum: Volume-weighted conviction signal
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_conviction, 60)

    # 3. Volatility Dampener: Non-linear Parkinson range transform
    # Using power of 2 to aggressively suppress high volatility tail-risk
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 4. Microstructure: Close-to-VWAP reversion signal
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Liquidity Gate: Amihud-lite proxy with 60-day window to match harness liquidity definition
    amihud = (ret.abs() / (panel['value'].unstack('secid') + 1e-6)).rolling(60).mean()
    liq_penalty = 1.0 / (1.0 + RANK(amihud))

    # 6. Macro Regime: USDRUB trend for currency-linked volatility scaling
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs())

    # 7. Signal Synthesis
    # Additive combination: Momentum trend weighted against gap and micro-reversion
    # Increased weights on reversal/gap components to lower style correlation
    raw_signal = (0.5 * ZSCORE(trend) - 0.25 * ZSCORE(micro_reversion) - 0.25 * ZSCORE(gap)) \
                 * vol_gate * liq_penalty * macro_mod

    # Final cross-sectional rank for stable beta-neutral book positioning
    return RANK(raw_signal)