from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns for all components to isolate alpha
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret

    # 1. New Mechanism: Volume-Price Divergence
    # Identifies exhaustion points where price moves are decoupled from volume
    price_chg = (c / c.shift(1)) - 1.0
    vol_chg = (vol / vol.shift(1)) - 1.0
    # Using rank correlation of volume and price changes over 20d to identify exhaustion
    vp_div = RANK(price_chg.rolling(20).corr(vol_chg))

    # 2. Dynamic Volatility: Parkinson range stability normalized over 20d/120d
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 20d lookback for higher responsiveness
    trend = RANK(EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Shortened lookback to 20d to reduce lag
    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 20), 0.5))

    # 5. Intraday Reversal: Captures mean reversion
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Composite Signal: Mixes momentum, microstructure, and idiosyncratic liquidity
    # Weights adjusted to integrate the new VP divergence mechanism
    raw_signal = (0.25 * trend - 0.20 * vp_div - 0.20 * amihud_diverg + 0.35 * intraday_rev)
    
    # Scale by volatility factor to prioritize stable alpha sources
    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # 7. Smoothing: Reduced window to 5d to improve turnover/autocorrelation balance
    # DECAYLINEAR persistence ensures signal survives T+1 execution requirements
    return RANK(DECAYLINEAR(scaled_signal, 5))