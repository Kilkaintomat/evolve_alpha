from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    prev_close = close.shift(1)

    # 1. Trend Momentum: Volume-weighted return
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_conviction, 60)

    # 2. Overnight Gap: Capture sentiment from close-to-open moves
    gap = (open_p / prev_close) - 1.0

    # 3. Microstructure: Amihud-based liquidity shock
    # Measures cost-adjusted impact; high rank implies high cost relative to impact
    amihud = (ret.abs() / (panel['value'].unstack('secid') + 1e-6)).rolling(60).mean()
    liq_shock = RANK(amihud)

    # 4. Volatility Gate: Parkinson range with non-linear boost
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 5. Macro-Regime Tilt: Dynamic scaling based on FX volatility trend
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_tilt = 1.0 - RANK(fx_trend.abs())

    # 6. Synthesis: Combine momentum, gap, and liquidity-aware reversal
    # Increased weight on reversal/gap to better capture mean reversion
    raw_signal = (0.5 * ZSCORE(trend) - 0.25 * ZSCORE(gap) - 0.25 * liq_shock) * vol_gate * macro_tilt

    # Final Rank output for cross-sectional stability
    return RANK(raw_signal)