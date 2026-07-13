from __future__ import annotations

import pandas as pd
import numpy as np

from helper import (
    EMA,
    RANK,
    REGBETA,
    TS_MEAN,
    TS_STD,
    ZSCORE,
    DECAYLINEAR,
    LOG,
    SIGN
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack essential price, volume, value, and market returns fields
    open_px = panel["open"].unstack("secid")
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    value = panel["value"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    div_yield = panel["div_yield"].unstack("secid")

    # 2. Extract macro indicators directly as wide DataFrames to prevent any index alignment issues
    usdrub_df = panel["usdrub"].unstack("secid")
    brent_df = panel["brent"].unstack("secid")

    # 3. Compute Parkinson high-low range volatility to proxy daily friction levels
    log_hl = LOG(high_px / (low_px + 1e-8))
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_vol = TS_MEAN(park_vol, 63)

    # 4. Filter idiosyncratic returns using a rolling 75-bar market beta
    beta = REGBETA(ret, mkt_ret, 75)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 5. Build a robust idiosyncratic price path representing stable trend quality
    res_std = TS_STD(res_ret, 63) + 1e-5
    std_res_ret = res_ret / res_std
    res_price_path = TS_MEAN(std_res_ret, 63) * 63

    # 6. Smooth macro changes over an EMA and 5-day delta on wide matrices
    usd_smooth = EMA(usdrub_df, 15)
    brent_smooth = EMA(brent_df, 15)
    usd_change = usd_smooth - usd_smooth.shift(5)
    brent_change = brent_smooth - brent_smooth.shift(5)

    # 7. Normalize macro changes over a rolling 126-bar window to prevent regime drift
    usd_norm = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_norm = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    macro_regime = usd_norm - brent_norm

    # 8. Estimate stock-specific sensitivity to macro changes to calculate the macro-aligned factor
    usd_beta = REGBETA(res_ret, usd_change, 126)
    brent_beta = REGBETA(res_ret, brent_change, 126)
    macro_tilt = (usd_beta - brent_beta) * macro_regime

    # 9. Decompose overnight gap vs intraday reversal, smoothed and scaled by rolling volatility
    prev_close = adj_close.shift(1)
    overnight_ret = (open_px / (prev_close + 1e-8) - 1.0)
    intraday_ret = (adj_close / (open_px + 1e-8) - 1.0)
    gap_reversal = overnight_ret - intraday_ret
    smoothed_gap_reversal = EMA(gap_reversal, 10)
    conditioned_reversal = smoothed_gap_reversal * (rolling_vol + 1e-5)

    # 10. Volume-surge price distance metric to capture liquidity and friction extremes
    vol_surge = volume / (TS_MEAN(volume, 20) + 1e-8)
    price_ma = TS_MEAN(adj_close, 20)
    price_distance = (adj_close - price_ma) / (price_ma + 1e-8)
    liquidity_pressure = price_distance * vol_surge

    # 11. Normalize all signals cross-sectionally using Rank Z-scores before blending
    norm_path = ZSCORE(RANK(res_price_path))
    norm_macro = ZSCORE(RANK(macro_tilt))
    norm_reversal = ZSCORE(RANK(conditioned_reversal))
    norm_liq = ZSCORE(RANK(liquidity_pressure))
    norm_div = ZSCORE(RANK(div_yield))

    # 12. Blend components into a diversified structural factor model
    blended_factor = (
        0.15 * norm_path +
        0.30 * norm_macro +
        0.25 * norm_reversal +
        0.15 * norm_liq +
        0.15 * norm_div
    )

    # 13. Smooth the ranks over 85 bars using linear decay to suppress turnover and transaction costs
    smoothed_factor = DECAYLINEAR(RANK(blended_factor), 85)

    # 14. Return clean, uniformly distributed cross-sectional ranks
    return RANK(smoothed_factor)