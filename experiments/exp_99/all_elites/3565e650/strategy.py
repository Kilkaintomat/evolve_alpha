from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters ---
    # Decay windows for each factor, made tunable to optimize their responsiveness.
    decay_mom_resid_window = 20
    decay_obv_slope_window = 10
    decay_vol_ratio_window = 5
    decay_range_vol_window = 10  # New tunable decay window for Parkinson's range volatility

    # Windows for Log Volume Ratio, made tunable
    vol_ratio_short_window = 21
    vol_ratio_long_window = 63

    # Window for Beta calculation, made tunable
    beta_window = 200

    # Window for OBV slope normalization
    obv_slope_delta_window = 21
    obv_norm_std_window = 10

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market. Tunable window for flexibility.
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over a year minus last month
    # Short-term window for exclusion is fixed at 10 days to avoid short-term reversal.
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 10)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days. Handles missing volume with 0 (no trade).
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Calculate OBV slope over a tunable window, normalized by its own standard deviation over a short window.
    # This makes the signal more robust to periods of high/low OBV volatility and increases responsiveness.
    obv_slope = DELTA(obv, obv_slope_delta_window) / (TS_STD(obv, obv_norm_std_window).fillna(0.0001))

    # --- Log Volume Ratio Factor ---
    # Captures changes in liquidity or investor interest by comparing short-term cumulative volume to long-term.
    # Logarithmic scaling handles skewness in volume data. Windows are tunable.
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window))
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))
    vol_ratio_factor = log_vol_short / log_vol_long

    # --- Parkinson's Range Volatility Factor (from Parent 2) ---
    # Captures volatility using high and low prices, indicating price path quality and microstructure.
    high = panel["high"].unstack("secid")  # Daily high price
    low = panel["low"].unstack("secid")    # Daily low price
    # Calculate (high - low) / (high + low) for normalization, avoiding division by zero.
    range_ratio = (high - low) / (high + low + 0.0001)
    # Calculate the mean range ratio over a 21-day window to smooth the signal.
    range_volatility = TS_MEAN(range_ratio, 21)

    # --- Factor Normalization and Combination ---
    # Normalize all factors using ZSCORE to place them on a comparable scale,
    # ensuring no single factor dominates due to magnitude differences.
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_range_vol = ZSCORE(range_volatility)

    # Combine normalized factors using DECAYLINEAR with individual tunable decay windows.
    # This emphasizes recent observations for each factor and allows for adaptive weighting.
    # Initial weights for each factor are set to 1.0, but can be explored further.
    combined_factor = (
        DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) + 
        DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) + 
        DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window) + 
        DECAYLINEAR(normalized_range_vol, decay_range_vol_window)
    )

    # Rank the combined factor cross-sectionally to obtain the final signal.
    # Ranking ensures a consistent cross-sectional ordering for portfolio construction.
    return RANK(combined_factor)