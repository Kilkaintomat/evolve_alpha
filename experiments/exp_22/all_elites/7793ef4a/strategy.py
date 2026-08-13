from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_SUM, RANK, REGBETA, EMA, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required market data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover_ratio = panel['turnover'].unstack('secid')

    # 1. Volume Pressure: Ratio of volume on up-moves vs down-moves
    up_v = v.where(c > prev_c, 0.0)
    dn_v = v.where(c <= prev_c, 0.0)
    pressure = TS_SUM(up_v, 60) / (TS_SUM(dn_v, 60) + 1e-9)
    # Increased decay window from 60 to 120 to reduce turnover/churn
    pressure_decayed = DECAYLINEAR(pressure, 120)

    # 2. Microstructure gap vs intraday move
    intra_move = (c - o).abs() + 1e-9
    gap_signal = (o - prev_c) / intra_move

    # 3. Structural trend component for Martin recency improvement
    # Long-term trend (252d) helps filter noise-driven drawdowns
    long_trend = (c - c.shift(252)) / c.shift(252)

    # 4. Volatility Normalization: Parkinson range
    log_range = (h / l).apply(np.log)**2
    parkinson = log_range.rolling(60).mean()**0.5

    # Combine the mechanisms with a liquidity-conditioned weight
    # Multiplying by turnover_ratio (smoothed) to down-weight noise
    liq_factor = EMA(turnover_ratio, 20)
    raw_signal = (pressure_decayed * (1.0 + gap_signal) + RANK(long_trend)) / (parkinson.replace(0, 1e-9)) * liq_factor

    # 5. Beta-Residualization: Ensure signal is idiosyncratic (40d beta window)
    beta = REGBETA(ret, mkt_ret, 40)
    residual_signal = raw_signal - beta.shift(1) * mkt_ret

    # Return normalized cross-sectional rank
    return RANK(ZSCORE(residual_signal))