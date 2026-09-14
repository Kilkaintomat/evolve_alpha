from __future__ import annotations

import numpy as np
import pandas as pd
from helper import (
    TS_MIN,
    TS_MAX,
    TS_MEAN,
    REGBETA,
    SHIFT,
    RANK,
    EMA,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack price series, returns, and turnover ratio
    c = panel["close"].unstack("secid")
    ac = panel["adj_close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # Adjust high and low prices causally for dividends/splits via adj_close/close ratio
    adj_factor = ac / (c + 1e-12)
    adj_h = h * adj_factor
    adj_lo = lo * adj_factor

    # Multi-horizon channel ranges on adjusted prices (100 bars ~ 10 days, 250 bars ~ 25 days)
    lo_100 = TS_MIN(adj_lo, 100)
    hi_100 = TS_MAX(adj_h, 100)
    rsv_100 = (ac - lo_100) / (hi_100 - lo_100 + 1e-12)

    lo_250 = TS_MIN(adj_lo, 250)
    hi_250 = TS_MAX(adj_h, 250)
    rsv_250 = (ac - lo_250) / (hi_250 - lo_250 + 1e-12)

    # Balanced multi-scale channel breakout indicator
    blended_rsv = 0.5 * rsv_100 + 0.5 * rsv_250

    # Relative turnover intensity: short-term activity (10 bars) over trailing baseline (50 bars)
    to_fast = TS_MEAN(turnover, 10)
    to_slow = TS_MEAN(turnover, 50) + 1e-12
    # Bound turnover multiplier smoothly to prevent isolated spikes
    vol_weight = np.clip(to_fast / to_slow, 0.5, 2.0)
    # Informed breakout signal: price range breakout supported by volume turnover
    informed_rsv = RANK(blended_rsv * vol_weight)

    # Trailing 250-bar market beta estimation for market-hedged residual returns
    beta = REGBETA(ret, mkt_ret, 250)
    hedged_ret = ret.sub(SHIFT(beta, 1).mul(mkt_ret, axis=0))
    res_mom_10 = RANK(TS_MEAN(hedged_ret, 10))

    # Blend informed breakout rank with idiosyncratic residual return momentum rank
    composite_signal = informed_rsv + res_mom_10

    # Explicit market co-movement residualization: remove beta-implied smoothed market return
    mkt_ret_smoothed = TS_MEAN(mkt_ret, 20)
    cum_mkt_bias = SHIFT(beta, 1).mul(mkt_ret_smoothed, axis=0)
    orthogonal_signal = RANK(composite_signal) - 0.5 * RANK(cum_mkt_bias)

    # Trailing exponential smoothing to maintain low turnover churn while keeping rank consistency
    final_factor = EMA(RANK(orthogonal_signal), 8)

    return final_factor