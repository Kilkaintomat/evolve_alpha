from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Trend Momentum: 20-day decay window for reactivity, but scaled by volatility for risk
    # Use vol_adj_ret to ensure we capture signal weight relative to noise
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 20)

    # 2. Intraday Pressure: Microstructure edge from overnight gaps and VWAP drift
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_drift = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - intraday_drift

    # 3. Dynamic Liquidity Gate: Abnormal Corwin-Schultz spread proxy (20d lookback)
    # Normalizing by mean spread identifies liquidity shocks
    log_hl = np.log((high / (low + 1e-9)).clip(1e-9, None))
    spread = (TS_MEAN(log_hl, 5) - np.log(TS_MAX(high, 5) / TS_MIN(low, 5) + 1e-9)) / 3.0
    abnormal_spread = spread / (TS_MEAN(spread, 20) + 1e-9)
    liquidity_gate = 1.0 / (1.0 + RANK(abnormal_spread.clip(0, None)))

    # 4. Volatility Management: Dynamic volatility target replacing static Parkinson range
    # Using rolling std as a proxy for regime-specific risk, inverted to scale exposure
    vol_target = TS_STD(ret, 60)
    vol_gate = 1.0 / (1.0 + RANK(vol_target.clip(0, None)))

    # 5. Trend Quality Gate: Signal-to-Noise filter to reduce churn from weak trends
    # This helps differentiate the strategy from pure momentum clones
    trend_sn = trend.abs() / (vol_target + 1e-9)
    quality_filter = 1.0 + 0.5 * ZSCORE(trend_sn)

    # 6. Synthesis: Balanced weighting of momentum and microstructure
    # Incorporating quality and risk gates to ensure signal robustness
    raw_signal = (0.5 * ZSCORE(trend) + 0.5 * ZSCORE(intraday_pressure)) * liquidity_gate * vol_gate * quality_filter

    # 7. Smoothing: Increased EMA window to 60 days to reduce portfolio churn
    # This directly optimizes for the turnover regularizer and improves consistency
    return RANK(EMA(raw_signal, 60))