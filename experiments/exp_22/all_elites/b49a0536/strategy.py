from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data. Ensure 0 valued volumes do not cause Nans.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Continuous Macro-Conditioning: Use tanh of 60d trend to smooth regime transitions.
    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_trend * 10.0)

    # 2. Dynamic Risk Control: Parkinson range volatility dampener, updated to be more responsive.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    # Dynamic lookback window for risk adjustment to prevent rigidity during regime shifts
    vol_dampener = 1.0 / (np.log1p(DECAYLINEAR(park, 40)) + 1.0)

    # 3. Microstructure: Decomposition of Overnight vs Intraday performance.
    overnight_gap = (o / c.shift(1)) - 1.0
    intraday_ret = (c / o) - 1.0
    micro_alpha = RANK(overnight_gap) - RANK(intraday_ret)

    # 4. Residual Trend: 63d decay-linear residual momentum.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 63)

    # 5. Liquidity: Rank-based Amihud to prevent outlier volume spikes from distorting signal.
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = RANK(amihud - TS_MEAN(amihud, 126))

    # 6. Composite Construction: Blend trend, liquidity, and microstructure, modulated by macro regime.
    # Using a 40d DECAYLINEAR smoothing here to reduce turnover and align with T+2 lag.
    raw_signal = (0.5 * trend * usd_regime + 0.3 * micro_alpha - 0.2 * liq_shock) * vol_dampener
    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 40), 1.5)

    # Final ranking for cross-sectional consistency
    return RANK(final_signal)