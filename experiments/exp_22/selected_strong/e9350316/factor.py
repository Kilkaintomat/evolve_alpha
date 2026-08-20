from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Alignment is critical for vector-based cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Use 20d EMA to track friction; prevents excessive noise from intraday data
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure
    # Parkinson range scaling used to estimate volatility regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend: Beta-neutralized momentum
    # Increased beta window to 120d for better persistence and precision
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Intraday Reversal
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Macro-Conditioning: USDRUB trend signal
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 7. Relative Lottery-Effect Penalty
    # Normalize extreme returns by local volatility to detect abnormal lottery behavior
    lottery_penalty = RANK(TS_MAX(ret, 60) / (TS_STD(ret, 60) + 1e-9))

    # 8. Composite Signal construction
    # Rebalanced weights for improved style robustness
    # Increased intraday weight to target shorter-term mean reversion
    raw_signal = (
        0.25 * trend_signal - 
        0.15 * cs_spread - 
        0.20 * amihud_divergence + 
        0.25 * intraday_rev - 
        0.10 * lottery_penalty + 
        0.05 * usd_trend
    )
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 9. Smoothing: Increased DECAYLINEAR window to 20 to reduce turnover impact
    # This stabilizes the rank-ordering of the long-only book
    return RANK(DECAYLINEAR(scaled_signal, 20))