from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-neutral residual return to isolate idiosyncratic alpha
    # Using 252-day regression to stay consistent with historical performance
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Overnight Gap Return: (Open_t / Close_{t-1}) - 1
    # Captures microstructure patterns independent of intraday momentum
    prev_close = close.shift(1)
    gap_ret = (open_p / (prev_close + 1e-9)) - 1

    # 3. Macro Regime Modulator: 20-day USDRUB trend
    # Used to bias the alpha factor towards regime-favorable environments
    macro_trend = usdrub.pct_change(5).rolling(20).mean()

    # 4. Range-based volatility (Parkinson) - normalized cross-sectionally
    log_range_sq = (np.log(high / (low + 1e-9)))**2
    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))
    norm_vol = ZSCORE(parkinson_vol)

    # 5. Liquidity measure: Extended 120-day window for stability
    # Amihud-style illiquidity component to capture microstructure frictions
    illiquidity = (residual_ret.abs() / (value + 1e-9)).rolling(120).median()
    vol_ema = EMA(volume, 60)
    abnormal_vol = volume / (vol_ema + 1e-9)

    # 6. Combined Alpha Factor
    # Blending idiosyncratic momentum, gap returns, and microstructure frictions
    # Macro-modulated to reduce style-proximity and enhance consistency
    momentum = residual_ret.rolling(20).mean()
    raw_signal = (ZSCORE(momentum) + ZSCORE(gap_ret)) * abnormal_vol * illiquidity / (norm_vol + 1.0)
    macro_modulated_signal = raw_signal * macro_trend

    # 7. Apply smoothing via DECAYLINEAR to increase persistence and reduce turnover cost
    # This forces the signal to be more stable over time, reducing turnover_reg impact
    smoothed_signal = DECAYLINEAR(macro_modulated_signal, 20)

    return ZSCORE(smoothed_signal)