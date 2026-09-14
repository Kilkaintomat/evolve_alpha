from __future__ import annotations

import numpy as np
import pandas as pd
from helper import (
    TS_MIN,
    TS_MAX,
    TS_MEAN,
    TS_STD,
    REGBETA,
    SHIFT,
    RANK,
    EMA,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required market inputs into wide (begin x secid) dataframes
    c = panel["close"].unstack("secid")
    adj_c = panel["adj_close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # Ratio to adjust high and low prices for splits and dividends
    adj_ratio = adj_c / (c + 1e-12)
    adj_h = h * adj_ratio
    adj_lo = lo * adj_ratio
    adj_vwap = vwap * adj_ratio

    # Multi-horizon channel bounds: fast (30 bars), intermediate (100 bars), long (250 bars)
    lo_30 = TS_MIN(adj_lo, 30)
    hi_30 = TS_MAX(adj_h, 30)
    rsv_30 = (adj_c - lo_30) / (hi_30 - lo_30 + 1e-12)

    lo_100 = TS_MIN(adj_lo, 100)
    hi_100 = TS_MAX(adj_h, 100)
    rsv_100 = (adj_c - lo_100) / (hi_100 - lo_100 + 1e-12)

    lo_250 = TS_MIN(adj_lo, 250)
    hi_250 = TS_MAX(adj_h, 250)
    rsv_250 = (adj_c - lo_250) / (hi_250 - lo_250 + 1e-12)

    # Blended multi-scale stochastic channel position across short, medium, and long horizons
    blended_rsv = 0.30 * rsv_30 + 0.40 * rsv_100 + 0.30 * rsv_250

    # Volume turnover intensity: ratio of short-term (10 bars) to baseline (50 bars) activity
    to_ratio = TS_MEAN(turnover, 10) / (TS_MEAN(turnover, 50) + 1e-12)
    vol_weight = np.clip(to_ratio, 0.6, 1.8)

    # Intraday VWAP relative positioning to isolate institutional accumulation
    vwap_bias = (adj_c - adj_vwap) / (TS_STD(adj_c, 20) + 1e-12)
    vwap_mult = np.clip(1.0 + 0.25 * np.tanh(vwap_bias), 0.75, 1.25)

    # Trailing return volatility over 20 bars to scale breakouts in calm regimes
    ret_vol = TS_STD(ret, 20) + 1e-6
    conviction_signal = ((blended_rsv - 0.5) / ret_vol) * vol_weight * vwap_mult

    # Trailing 250-bar market beta estimation for systematic drift neutralization
    beta = REGBETA(ret, mkt_ret, 250)
    mkt_drift = TS_MEAN(mkt_ret, 20)
    mkt_bias = SHIFT(beta, 1).mul(mkt_drift, axis=0)

    # Trailing 50-bar intermediate momentum hedge to limit style overload
    mom_50 = (adj_c - SHIFT(adj_c, 50)) / (SHIFT(adj_c, 50) + 1e-12)

    # Cross-sectional blend: alpha signal hedged against market drift and raw momentum
    alpha_signal = RANK(conviction_signal) - 0.35 * RANK(mkt_bias) - 0.20 * RANK(mom_50)

    # Final exponential moving average over 6 bars to ensure low turnover and stable execution
    return EMA(RANK(alpha_signal), 6)