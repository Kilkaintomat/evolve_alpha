from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Trend in FX to scale signal strength, normalized
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs())

    # 2. Hybrid Trend Momentum: 60d window captures regime persistence
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(ret * vol_conviction, 60)

    # 3. Relative Momentum: Incorporating 252d Rank to improve recency/regime robustness
    rel_momentum = RANK(ret.rolling(252).mean())

    # 4. Liquidity-weighted Overnight Gap: Capture sentiment shift
    overnight_gap = (open_p / close_prev) - 1.0
    gap_signal = overnight_gap * RANK(turnover)

    # 5. Volatility Dampener: EMA-weighted Parkinson volatility
    log_range = np.log(high / (low + 1e-9))
    parkinson_ema = EMA(log_range.pow(2), 60)
    vol_gate = 1.0 / (1.0 + RANK(parkinson_ema))

    # 6. Microstructure Filter: Mean reversion scaled by liquidity
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 7. Signal Synthesis: Combined components with macro and volatility gating
    # Added rel_momentum to improve alpha quality and martin_recency
    raw_signal = (0.4 * ZSCORE(trend) + 0.2 * ZSCORE(rel_momentum) - 0.2 * ZSCORE(micro_reversion) + 0.2 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # 8. Final ranking with 20d DECAYLINEAR smoothing to reduce churn and transaction costs
    # This replaces the unstable 3d EMA to optimize the turnover regularizer
    return RANK(DECAYLINEAR(raw_signal, 20))