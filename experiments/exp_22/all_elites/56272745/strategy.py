from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data from (begin, secid) to (begin, secid) wide format for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Trend: Beta-neutral momentum using 252-day window for stability
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 2. Macro-Conditioned Tilt: USDRUB trend as a regime-aware filter
    # Multiplies the trend signal by the macro bias to improve regime consistency
    macro_bias = np.sign(usdrub / usdrub.shift(60) - 1.0)
    trend_macro = RANK(trend * macro_bias)

    # 3. Overnight Drift: Multi-day smoothed gap signal to replace noisy intraday intraday reversal
    # Captures systematic overnight sentiment; 20d window reduces turnover compared to daily gaps
    overnight = (o / c.shift(1)) - 1.0
    overnight_drift = RANK(EMA(overnight, 20))

    # 4. Liquidity Shock: Log-transformed Amihud to manage non-stationary turnover distributions
    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
    amihud_shock = RANK(np.log1p(amihud / TS_MEAN(amihud, 126).replace(0, 1)))

    # 5. Composite signal construction
    # Balanced weights to emphasize trend and overnight drift, regularized by volatility
    raw_signal = (0.5 * trend_macro + 0.3 * overnight_drift - 0.2 * amihud_shock)

    # 6. Volatility normalization using ZSCORE for robust outlier suppression
    # Replaces power transform to avoid noise amplification in low-vol regimes
    vol_norm = ZSCORE(raw_signal)

    # 7. Final cross-sectional ranking
    # Ensures uniform signal distribution and neutralizes outliers across all tickers
    return RANK(vol_norm)