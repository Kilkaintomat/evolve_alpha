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
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    value = panel["value"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 2. Decompose overnight gap returns and intraday returns
    # Shifting the close to avoid look-ahead and extract pure overnight gap movements
    prev_close = adj_close.shift(1)
    overnight_ret = (open_px / prev_close - 1.0).fillna(0.0)
    intraday_ret = (adj_close / open_px - 1.0).fillna(0.0)

    # 3. Create a structural spread: Overnight Momentum vs Intraday Reversal
    # Overnight gap returns tend to persist, while intraday moves mean-revert
    on_mom = RANK(EMA(overnight_ret, 21))
    intra_rev = -RANK(EMA(intraday_ret, 21))
    on_off_spread = ZSCORE(on_mom + intra_rev)

    # 4. Estimate market beta to extract clean company-specific (idiosyncratic) movements
    mkt_beta = REGBETA(ret, mkt_ret, 75)
    res_ret = ret - mkt_beta.shift(1) * mkt_ret

    # 5. Measure Amihud Illiquidity adjusted by both intraday and overnight return components
    # Dividing total return impact by smoothed turnover/value captures liquidity-driven pricing pressure
    total_return_magnitude = abs(intraday_ret) + abs(overnight_ret)
    value_smooth = TS_MEAN(value, 63) + 1e-8
    amihud_proxy = (total_return_magnitude * 1e6) / value_smooth
    amihud_smooth = EMA(amihud_proxy, 63)

    # 6. Build an idiosyncratic trend path to measure proximity to rolling peaks
    # Standardizing returns prevents cumulative scale drift over long horizons
    rolling_vol_res = TS_STD(res_ret, 63) + 1e-5
    norm_res_ret = res_ret / rolling_vol_res
    res_px = (1.0 + norm_res_ret.fillna(0.0).clip(-0.1, 0.1)).cumprod()
    rolling_max = TS_MAX(res_px, 252)
    proximity = res_px / (rolling_max + 1e-5)

    # 7. Define breakout signal: rank-multiplied trend and liquidity pressure to eliminate outlier skew
    breakout_signal = RANK(proximity) * RANK(amihud_smooth)

    # 8. Extract macro time series indicators using single-column slicing to ensure 1D structures
    usdrub_1d = panel["usdrub"].unstack("secid").iloc[:, 0]
    brent_1d = panel["brent"].unstack("secid").iloc[:, 0]

    # 9. Compute smooth trends for macro variables
    usd_smooth = EMA(usdrub_1d, 15)
    brent_smooth = EMA(brent_1d, 15)
    usd_change = usd_smooth - usd_smooth.shift(5)
    brent_change = brent_smooth - brent_smooth.shift(5)

    # 10. Normalize macro changes using rolling time-series operators (NOT cross-sectional ZSCORE)
    usd_norm = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_norm = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    macro_regime = usd_norm - brent_norm

    # 11. Estimate asset sensitivity to the exchange rate changes
    usd_beta = REGBETA(res_ret, usd_change, 126)

    # 12. Create the macro alignment factor by scaling stock sensitivity by the active macro regime
    macro_alignment = usd_beta.mul(macro_regime, axis=0)

    # 13. Combine the standardized signals to ensure balanced cross-sectional representation
    joint_factor = ZSCORE(breakout_signal) + ZSCORE(macro_alignment) + ZSCORE(on_off_spread)

    # 14. Apply a slow 75-bar linear decay filter to the joint factor before scaling to ranks
    # This keeps turnover extremely low while preserving uniform rank intervals
    decayed_factor = DECAYLINEAR(joint_factor, 75)

    return RANK(decayed_factor)