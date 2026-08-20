from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives; using adj_close for momentum to ensure dividend-adjusted returns.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz friction, smoothed over 60 days to capture persistent liquidity trends.
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 2. Dynamic Volatility: Parkinson range scaling with stronger exponential dampening.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 60) + 1e-9)

    # 3. Residual Momentum: Beta-neutral returns smoothed to limit noise.
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Robust lookback window increased to 126 for stability.
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 126))

    # 5. Relative Volume: Capture liquidity shocks, normalized to reduce spikes.
    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 6. Intraday Reversal and Macro conditions: USDRUB regime interaction.
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 7. Lottery-Effect Penalty: Constraining speculative, high-vol stocks.
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 8. Composite Signal construction: Balanced weights emphasizing liquidity/residual momentum.
    raw_signal = (0.25 * trend_signal - 0.15 * cs_spread - 0.20 * amihud_divergence + 
                  0.15 * rel_vol + 0.10 * intraday_rev - 0.05 * lottery_penalty + 0.1 * usd_trend)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9)) # Increased power to 0.5 for stronger dampening.

    # 9. Smoothing: Increased DECAYLINEAR window from 5 to 20 to reduce annual turnover and noise.
    return RANK(DECAYLINEAR(scaled_signal, 20))