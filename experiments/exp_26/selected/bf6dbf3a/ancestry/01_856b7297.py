from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, SHIFT, REGBETA, EMA, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Idiosyncratic alpha: Beta-neutral residual return
    # Uses 252-day regression to identify stock-specific price path
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Overnight Gap Return
    # Captures price action during the non-trading hours, distinct from daily momentum
    prev_close = close.shift(1)
    overnight_gap = (open_price / prev_close) - 1.0

    # 3. Volatility: Parkinson range-based volatility
    # Log range squared as a proxy for intraday noise; normalized by rolling sum
    log_range_sq = (np.log(high / low))**2
    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))

    # 4. Liquidity: Rank-transformed Amihud illiquidity
    # Using RANK suppresses outliers and forces a uniform signal distribution for robustness
    illiquidity = RANK((residual_ret.abs() / (value + 1e-9)).rolling(60).median())

    # 5. Combined Mechanism
    # Mix momentum, gaps, and liquidity control; rank-based components ensure stability
    momentum = residual_ret.rolling(20).mean()
    raw_signal = (momentum + 0.5 * overnight_gap) / (parkinson_vol + 1e-9) * illiquidity

    # 6. Turnover reduction
    # Apply decay-based smoothing to reduce high-frequency rank shifts (turnover)
    # This increases autocorrelations and lowers the turnover penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 10)

    return RANK(smoothed_signal)