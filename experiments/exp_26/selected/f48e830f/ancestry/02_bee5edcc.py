from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Momentum: Use volume-weighted return to capture institutional conviction
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_conviction, 60)

    # 2. Volatility Dampener: Parkinson range for intraday idiosyncratic risk estimation
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 3. Microstructure Filter: Close-to-VWAP divergence proxy
    # Acts as a reversal signal to hedge against momentum exhaustion
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Liquidity Gate: Amihud-lite proxy (AbsRet / DollarVolume) as a cost-penalty
    # Penalizes signals where liquidity is poor relative to price movement
    amihud = (ret.abs() / (panel['value'].unstack('secid') + 1e-6)).rolling(20).mean()
    liq_penalty = 1.0 / (1.0 + RANK(amihud))

    # 5. Macro Regime Gate: USDRUB 60-day trend scaling
    # Modulates exposure based on currency stability
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs())

    # 6. Signal Synthesis
    # Additive combination with cross-sectional ZSCORE to balance components
    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion)) * vol_gate * liq_penalty * macro_mod

    # 7. Final Rank output for beta-neutral book stability
    return RANK(raw_signal)