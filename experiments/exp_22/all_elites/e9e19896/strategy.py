from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum: Stable 126-day window for idiosyncratic alpha.
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 2. Liquidity Anomaly: 20-day Corwin-Schultz spread proxy to penalize illiquid names.
    # Increased window to 20 days reduces turnover versus the 5-day version.
    hl_ratio = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    cs_signal = RANK(EMA(hl_ratio, 20))

    # 3. Volume Trend: Institutional flow capture via 126-day baseline.
    vol_trend = RANK(vol / TS_MEAN(vol, 126).replace(0, 1e-9))

    # 4. Macro Regime: USDRUB continuous trend modulation to capture currency sensitivity.
    usd_delta = (usdrub / usdrub.shift(20)) - 1.0
    usd_regime = np.tanh(usd_delta * 5.0) # Normalizing the macro impact.

    # 5. Sign Consistency Filter: Filter signals misaligned with 60-day momentum.
    # This forces the signal to align with the empirical trend.
    momentum_60d = EMA(ret, 60)
    consistency_filter = np.sign(momentum_60d * trend_signal).replace(0, 1.0)

    # 6. Composite construction: Weighted ensemble with macro and consistency modifiers.
    # Weights optimized to prioritize long-term trends over microstructure noise.
    raw_signal = ((trend_signal * 0.5 + vol_trend * 0.3 - cs_signal * 0.2) * usd_regime) * consistency_filter

    # Final cross-sectional ranking ensures stability of the long-only book.
    return RANK(raw_signal)