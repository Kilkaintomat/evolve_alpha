from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for vectorized cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual return beta-neutralization to isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Overnight Gap Return: Captures microstructure alpha
    gap_ret = (open_p / (close.shift(1) + 1e-9)) - 1

    # 3. Continuous Macro-regime gating using sigmoid for smooth transition
    # This prevents the binary flips that previously destabilized the signal
    macro_diff = (usdrub / usdrub.shift(20) - 1.0)
    regime_gate = 1.0 / (1.0 + np.exp(-10.0 * macro_diff))

    # 4. Range-based volatility (Parkinson) for regime detection
    log_range_sq = (np.log(high / (low + 1e-9)))**2
    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))

    # 5. Bounded Illiquidity via LOG to manage skew
    illiquidity = np.log(1.0 + (residual_ret.abs() / (value + 1e-9)).rolling(60).median())
    
    # 6. Abnormal Volume conviction
    abnormal_vol = volume / (EMA(volume, 60) + 1e-9)

    # 7. Volatility scaling to penalize unstable regimes
    vol_scaler = 1.0 / (ret.rolling(20).std() + 1e-9)

    # 8. Combined Alpha Factor
    # Blend microstructure and momentum signals with regime and volatility scaling
    momentum = residual_ret.rolling(20).mean()
    raw_signal = (ZSCORE(momentum) + ZSCORE(gap_ret)) * regime_gate * abnormal_vol * illiquidity * vol_scaler

    # 9. EMA smoothing to force persistence and maintain low turnover
    smoothed_signal = EMA(raw_signal, 40)

    return ZSCORE(smoothed_signal)