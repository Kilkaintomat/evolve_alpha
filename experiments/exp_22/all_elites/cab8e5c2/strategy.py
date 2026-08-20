from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SIGNEDPOWER, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # Calculate beta-residual returns for all components
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility: Parkinson range stability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback
    trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Beta-neutralized via res_ret
    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 20), 0.5))

    # 5. Intraday Reversal
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Regime conditioning: Brent trend dampening factor
    # Dampen signals when oil price trend is highly unstable or reversing
    brent_trend = (brent / brent.shift(20)) - 1.0
    regime_filter = RANK(brent_trend.rolling(20).std())

    # 7. Lottery-Effect Penalty: Beta-neutralised via res_ret
    lottery = RANK(TS_MAX(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 8. Composite Signal: Dynamically weighted components with inverse volatility bias
    # We reduce the influence of components with high recent range volatility
    raw_signal = (0.25 * trend - 0.15 * cs_spread - 0.20 * amihud_diverg - 0.15 * regime_filter + 
                  0.25 * intraday_rev - 0.10 * lottery)
    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # 9. Smoothing: 8d decay ensures signal survival for T+1 execution
    # DECAYLINEAR persistence maintains ranking stability
    return RANK(DECAYLINEAR(scaled_signal, 8))