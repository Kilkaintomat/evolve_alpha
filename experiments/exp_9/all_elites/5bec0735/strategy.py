from __future__ import annotations

import pandas as pd
import numpy as np # Import numpy for correlation coefficient

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, LOG, CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters for various factor components
    beta_window = 90  # Tunable: Window for rolling beta calculation, made tunable for better market responsiveness.
    mom_resid_long_window = 252 # Tunable: Long window for residual momentum for capturing longer trends.
    mom_resid_short_window = 21 # Tunable: Short window for residual momentum for capturing shorter trends.
    obv_slope_window = 42 # Tunable: Window for OBV delta to calculate slope, made tunable for sensitivity.
    obv_mean_vol_window = 126 # Tunable: Window for mean volume normalization, made tunable for adaptability.
    price_path_r2_window = 63 # Tunable: Window for price path R-squared calculation, made tunable for trend quality.
    corr_window = 21 # Tunable: Window for price-volume correlation, made tunable for relationship between price and volume.
    vwap_pressure_window = 20 # Tunable: Window for VWAP pressure calculation, for capturing intraday dynamics.

    # Tunable weights for combining normalized factors
    w_mom_resid = 1.0 # Tunable weight for residual momentum factor.
    w_obv_slope = 1.0 # Tunable weight for OBV slope factor.
    w_price_path_r2 = 1.0 # Tunable weight for price path R-squared factor.
    w_pv_corr = 1.0  # Tunable weight for price-volume correlation factor.
    w_vwap_pressure = 1.0 # Tunable weight for the new VWAP pressure factor.

    # DECAYLINEAR windows for smoothing combined factors
    dl_mom_resid = 10 # Tunable DECAYLINEAR window for residual momentum.
    dl_obv_slope = 10 # Tunable DECAYLINEAR window for OBV slope.
    dl_price_path_r2 = 10 # Tunable DECAYLINEAR window for price path R-squared.
    dl_pv_corr = 10 # Tunable DECAYLINEAR window for price-volume correlation.
    dl_vwap_pressure = 10 # Tunable DECAYLINEAR window for VWAP pressure.

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market
    # Using a tunable beta_window for adaptability, addressing the 'rigid' insight about beta_window.
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over tunable long window minus short window.
    # This captures the longer-term trend while avoiding short-term reversals. Tunable windows address 'rigid' insight.
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()

    # Calculate OBV slope over obv_slope_window days, normalized by the obv_mean_vol_window-day mean volume.
    # This aims to identify persistent volume accumulation/distribution and is now more adaptable with tunable windows.
    obv_slope = DELTA(obv, obv_slope_window) / TS_MEAN(vol, obv_mean_vol_window)

    # --- Price Path Quality Factor ---
    # Calculate R-squared of the log-return path against time over price_path_r2_window days.
    # This measures the linearity and quality of the price trend using log-returns instead of log-prices.
    price_path_r2 = px.rolling(window=price_path_r2_window).apply(lambda x: np.corrcoef(LOG(x).diff(1).dropna(), np.arange(len(x)-1))[0, 1]**2 if len(x) > 1 else np.nan, raw=False)

    # --- Price-Volume Correlation Factor ---
    # Calculate the correlation between log-price changes and log-volume changes.
    # This factor captures the relationship between price movement and trading activity.
    price_volume_corr = CORR(LOG(px).diff(), LOG(vol.fillna(0.0)).diff(), corr_window)

    # --- New Factor: VWAP Pressure (Close vs VWAP) ---
    # This factor captures the pressure from intraday trading by comparing the closing price to the VWAP.
    # A higher (close - vwap) suggests buying pressure, while lower suggests selling pressure.
    vwap = panel["vwap"].unstack("secid") # Volume-weighted average price
    # Calculate the difference and normalize by the VWAP, then smooth.
    vwap_pressure = (px - vwap) / vwap.rolling(vwap_pressure_window).std()

    # --- Factor Combination ---
    # Normalize factors using ZSCORE to put them on a comparable scale.
    # This ensures neither factor dominates the combined signal due to magnitude differences.
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_price_path_r2 = ZSCORE(price_path_r2)
    normalized_price_volume_corr = ZSCORE(price_volume_corr)
    normalized_vwap_pressure = ZSCORE(vwap_pressure) # Normalize the new VWAP pressure factor

    # Combine the normalized factors additively with tunable weights and DECAYLINEAR smoothing.
    # Tunable weights address the 'factor_combination_weighting' insight and allow for flexible contribution.
    combined_factor = (
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, dl_mom_resid) +
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, dl_obv_slope) +
        w_price_path_r2 * DECAYLINEAR(normalized_price_path_r2, dl_price_path_r2) +
        w_pv_corr * DECAYLINEAR(normalized_price_volume_corr, dl_pv_corr) +
        w_vwap_pressure * DECAYLINEAR(normalized_vwap_pressure, dl_vwap_pressure)
    )

    # Rank the combined factor cross-sectionally to get the final signal.
    # Removed SCALE as RANK already handles normalization, addressing 'redundant_ranking' insight.
    return RANK(combined_factor)