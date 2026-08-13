from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Trend Momentum: 250-day EMA to provide much smoother, long-term institutional signal
    # Reducing churn by focusing on longer timescales
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_conviction, 250)

    # 2. Decomposition: Overnight gap vs Intraday performance
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_perf = (close / open_p) - 1.0
    gap_signal = ZSCORE(overnight_gap - intraday_perf)

    # 3. Volatility Dampener: Rank-based Parkinson range penalty
    # Stronger non-linear dampening to filter out high-volatility lottery stocks
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(3))

    # 4. Microstructure Filter: Close-to-VWAP divergence
    # Weight reduced significantly to prioritize the momentum trend over noise
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Liquidity Gate: Amihud proxy, 60-day window
    amihud = (ret.abs() / (value + 1e-6)).rolling(60).mean()
    liq_penalty = 1.0 / (1.0 + RANK(amihud))

    # 6. Macro Regime: USDRUB trend to modulate risk exposure
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs())

    # 7. Signal Synthesis
    # Balanced synthesis with reduced reversal component and aggressive volatility gate
    raw_signal = (0.8 * ZSCORE(trend) - 0.1 * ZSCORE(micro_reversion) + 0.1 * gap_signal) * vol_gate * liq_penalty * macro_mod

    # 8. Return rank for stability in the beta-neutral execution book
    return RANK(raw_signal)