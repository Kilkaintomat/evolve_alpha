from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the cross-section
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns to isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 60).shift(1) # Dynamic beta window for regime adaptation
    res_ret = ret - beta * mkt_ret

    # 1. Price-Volume Divergence: Captures exhaustion via price-volume correlation
    price_chg = (c / c_prev) - 1.0
    vol_chg = (vol / vol.shift(1)) - 1.0
    vp_div = RANK(price_chg.rolling(20).corr(vol_chg))

    # 2. Parkinson volatility for risk-adjustment, stabilized by ZSCORE
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = ZSCORE(EMA(park, 20))

    # 3. Residual Trend: Beta-neutral momentum using 20d lookback
    trend = RANK(EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying localized liquidity shocks
    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 5), 0.5)) # Faster 5d lookback

    # 5. Microstructure Reversal: Combined Intraday and Overnight Gap
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
    overnight_gap = RANK((o / c_prev) - 1.0)

    # 6. Composite Signal construction
    # Increased weight on reversal components; scaled by ZSCORE-dampened vol to control churn
    raw_signal = (0.2 * trend - 0.15 * vp_div - 0.15 * amihud_diverg + 0.3 * intraday_rev + 0.2 * overnight_gap)
    scaled_signal = raw_signal / (vol_term.abs() + 1.0)

    # 7. Smoothing: Reduced DECAYLINEAR window to 10d to increase signal responsiveness
    return RANK(DECAYLINEAR(scaled_signal, 10))