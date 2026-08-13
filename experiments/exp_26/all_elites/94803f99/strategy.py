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

    # 1. Trend Momentum: Increased to 120-day EMA to provide smoother, more persistent institutional signal
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_conviction, 120)

    # 2. Decomposition: Overnight gap vs Intraday performance
    # Focus purely on the gap signal to capture non-trading hour information diffusion
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_perf = (close / open_p) - 1.0
    gap_signal = ZSCORE(overnight_gap - intraday_perf)

    # 3. Volatility Dampener: Parkinson range for idiosyncratic risk
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 4. Microstructure Filter: Close-to-VWAP divergence
    # Reduced weight to -0.2 to lower turnover and avoid excessive churn from daily noise
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Liquidity Gate: Amihud proxy, 60-day window to maintain structural robustness
    amihud = (ret.abs() / (value + 1e-6)).rolling(60).mean()
    liq_penalty = 1.0 / (1.0 + RANK(amihud))

    # 6. Macro Regime: USDRUB trend, shortened window to increase sensitivity to recent shocks
    fx_trend = (usdrub / usdrub.shift(20)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs())

    # 7. Signal Synthesis
    # Shifted weights towards the trend momentum (0.8) and reduced microstructure reversion (-0.2)
    # to prioritize high-conviction trends over fast-decaying micro-reversions.
    raw_signal = (0.8 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion) + 0.2 * gap_signal) * vol_gate * liq_penalty * macro_mod

    # 8. Return rank for stability in the beta-neutral execution book
    return RANK(raw_signal)