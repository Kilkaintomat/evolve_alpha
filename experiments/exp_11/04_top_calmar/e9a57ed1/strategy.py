from __future__ import annotations

import pandas as pd
import numpy as np

from helper import (
    RANK,
    ZSCORE,
    TS_MEAN,
    TS_STD,
    TS_MAX,
    EMA,
    REGBETA,
    DELTA,
    DECAYLINEAR,
    LOG,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack essential price, volume, and returns fields
    adj_close = panel["adj_close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    value = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 2. Decompose overnight gap returns and intraday returns to capture distinct information channels
    # Shifting the close to avoid look-ahead and extract pure overnight gap movements
    prev_close = adj_close.shift(1)
    overnight_ret = (open_px / prev_close - 1.0).fillna(0.0)
    intraday_ret = (adj_close / open_px - 1.0).fillna(0.0)

    # 3. Estimate market beta to extract clean company-specific (idiosyncratic) movements
    mkt_beta = REGBETA(ret, mkt_ret, 75)
    res_ret = ret - mkt_beta.shift(1) * mkt_ret

    # 4. Measure Amihud Illiquidity adjusted by both intraday and overnight return components
    # Dividing total return impact by smoothed value turnover captures liquidity-driven pricing pressure
    total_return_magnitude = abs(intraday_ret) + abs(overnight_ret)
    value_smooth = TS_MEAN(value, 63) + 1e-8
    amihud_proxy = (total_return_magnitude * 1e6) / value_smooth
    amihud_smooth = EMA(amihud_proxy, 63)

    # 5. Build an idiosyncratic trend path to measure proximity to rolling peaks
    # Standardizing returns prevents cumulative scale drift over long horizons
    rolling_vol_res = TS_STD(res_ret, 63) + 1e-5
    norm_res_ret = res_ret / rolling_vol_res
    res_px = (1.0 + norm_res_ret.fillna(0.0).clip(-0.1, 0.1)).cumsum()
    rolling_max = TS_MAX(res_px, 252)
    proximity = res_px - rolling_max

    # 6. Define breakout signal: strong idiosyncratic price path combined with liquidity pressure
    # Use RANK multiplication to prevent outlier distortion from extreme Amihud values
    breakout_signal = RANK(proximity) * RANK(amihud_smooth)

    # 7. Extract macro time series indicators using single-column slicing to ensure 1D structures
    # Selecting the first column resolves the redundancy of computing on identical columns
    usdrub_1d = panel["usdrub"].unstack("secid").iloc[:, 0]
    brent_1d = panel["brent"].unstack("secid").iloc[:, 0]

    # 8. Compute smooth trends for macro variables
    usd_smooth = EMA(usdrub_1d, 15)
    brent_smooth = EMA(brent_1d, 15)
    usd_change = usd_smooth - usd_smooth.shift(5)
    brent_change = brent_smooth - brent_smooth.shift(5)

    # 9. Normalize macro changes using rolling time-series operators (NOT cross-sectional ZSCORE)
    # This prevents the index misalignment error from applying cross-sectional functions to 1D Series
    usd_norm = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_norm = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    macro_regime = usd_norm - brent_norm

    # 10. Estimate asset sensitivity to the exchange rate and commodity trends
    usd_beta = REGBETA(res_ret, usd_change, 126)
    brent_beta = REGBETA(res_ret, brent_change, 126)
    joint_macro_beta = usd_beta - brent_beta

    # 11. Create the macro alignment factor by scaling stock sensitivity by the active macro regime
    macro_alignment = joint_macro_beta.mul(macro_regime, axis=0)

    # 12. Include an overnight premium versus intraday reversal spread factor
    overnight_vs_intraday = RANK(overnight_ret) - RANK(intraday_ret)

    # 13. Combine the standardized signals to ensure balanced cross-sectional representation
    joint_factor = ZSCORE(breakout_signal) + ZSCORE(macro_alignment) + 0.5 * ZSCORE(overnight_vs_intraday)

    # 14. Apply a slow 75-bar linear decay filter to minimize the turnover penalty and protect RankICIR
    # Decay is applied directly on the joint_factor before RANK to prevent rank distortion
    smoothed_factor = DECAYLINEAR(joint_factor, 75)

    return RANK(smoothed_factor)