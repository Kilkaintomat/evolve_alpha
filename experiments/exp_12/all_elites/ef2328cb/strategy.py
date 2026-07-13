"""Multi-horizon idiosyncratic trend consistency factor with volume scaling and turnover smoothing.

We extract idiosyncratic returns via rolling REGBETA against the market (IMOEX),
scale consistency signs by relative trading volume, blend across medium-to-long horizons,
and smooth with a decay filter to keep turnover low.
"""
from __future__ import annotations

import pandas as pd

from helper import (
    DECAYLINEAR,
    EMA,
    RANK,
    REGBETA,
    SIGN,
    TS_MEAN,
    TS_STD,
    ZSCORE,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw series from the panel unstacked by security
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    volume = panel["volume"].unstack("secid")

    # 2. Estimate 63-day rolling beta to the market portfolio
    # This allows us to strip out beta-neutral idiosyncratic returns
    beta = REGBETA(ret, mkt_ret, 63)

    # 3. Compute beta-residual (idiosyncratic) returns
    # Shift beta by 1 to avoid lookahead of current bar's beta on contemporary returns
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 4. Compute relative volume to weight conviction
    # We use a rolling 63-day standard deviation to build a trailing Z-score of volume
    vol_ma = TS_MEAN(volume, 63)
    vol_std = TS_STD(volume, 63)
    vol_z = (volume - vol_ma) / (vol_std + 1e-8)

    # 5. Measure volume-weighted idiosyncratic return consistency
    # Scale the sign of idiosyncratic return by the relative volume score
    weighted_sign = SIGN(resid_ret) * vol_z

    # 6. Blend trend consistency across multiple horizons (medium to slow)
    # We avoid short horizons (<40 days) to prevent fast decay and high turnover costs
    blend = None
    horizons = [42, 63, 126, 252]
    for lag in horizons:
        # Compute the trailing average of the volume-weighted consistency sign
        consistency = TS_MEAN(weighted_sign, lag)
        # Rank cross-sectionally at each horizon
        r_cons = RANK(consistency)
        blend = r_cons if blend is None else blend + r_cons

    blend = blend / len(horizons)

    # 7. Apply linear decay smoothing to reduce high-frequency rank reshuffling
    # This directly keeps the annual signal turnover below critical thresholds (autocorr >= 0.9)
    smooth_blend = DECAYLINEAR(blend, 21)

    # 8. Return the final cross-sectional rank of the smoothed signal
    return RANK(smooth_blend)