from __future__ import annotations

import pandas as pd
import numpy as np # Import numpy for correlation coefficient

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, LOG, CORR, SCALE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters for various factor components
    beta_window = 90  # Window for rolling beta calculation, made tunable
    mom_resid_long_window = 252 # Long window for residual momentum, made tunable
    mom_resid_short_window = 21 # Short window for residual momentum, made tunable
    obv_slope_window = 42 # Window for OBV delta to calculate slope, made tunable
    obv_mean_vol_window = 126 # Window for mean volume normalization, made tunable
    price_path_r2_window = 63 # Window for price path R-squared calculation, made tunable
    corr_window = 21 # Window for price-volume correlation, made tunable
    vwap_pressure_window = 21 # New tunable window for VWAP pressure factor

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market
    # Using a tunable beta_window for adaptability.
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over tunable long window minus short window.
    # This captures the longer-term trend while avoiding short-term reversals.
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()

    # Calculate OBV slope over obv_slope_window days, normalized by the obv_mean_vol_window-day standard deviation of volume.
    # Normalizing by volatility of volume instead of mean volume can make the signal more robust.
    obv_slope = DELTA(obv, obv_slope_window) / TS_STD(vol, obv_mean_vol_window)

    # --- Price Path Quality Factor ---
    # Calculate R-squared of the log-return path against time over price_path_r2_window days.
    # This measures the linearity and quality of the price trend using log-returns instead of log-prices.
    price_path_r2 = px.rolling(window=price_path_r2_window).apply(lambda x: np.corrcoef(LOG(x).diff(1).dropna(), np.arange(len(x)-1))[0, 1]**2 if len(x) > 1 else np.nan, raw=False)

    # --- Price-Volume Correlation Factor ---
    # Calculate the correlation between log-price changes and log-volume changes.
    # This factor captures the relationship between price movement and trading activity.
    price_volume_corr = CORR(LOG(px).diff(), LOG(vol.fillna(0.0)).diff(), corr_window)

    # --- VWAP Pressure Factor ---
    # New factor: (VWAP - Close) as a measure of intraday trading pressure.
    # VWAP above close suggests selling pressure, below suggests buying pressure.
    vwap = panel["vwap"].unstack("secid") # Volume-weighted average price
    # Calculate raw VWAP pressure
    raw_vwap_pressure = vwap - px
    # Smooth the VWAP pressure over a tunable window to capture more persistent signals.
    vwap_pressure = TS_MEAN(raw_vwap_pressure, vwap_pressure_window)

    # --- Factor Combination ---
    # Normalize factors using ZSCORE to put them on a comparable scale.
    # This ensures neither factor dominates the combined signal due to magnitude differences.
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_price_path_r2 = ZSCORE(price_path_r2)
    normalized_price_volume_corr = ZSCORE(price_volume_corr)
    normalized_vwap_pressure = ZSCORE(vwap_pressure) # Normalize the new factor

    # Combine the normalized factors additively.
    # Combining distinct drivers of alpha (residual momentum, volume flow, trend quality, price-volume interaction, VWAP pressure)
    # should lead to a more robust and higher-performing overall factor.
    combined_factor = normalized_mom_resid + normalized_obv_slope + normalized_price_path_r2 + normalized_price_volume_corr + normalized_vwap_pressure

    # Apply cross-sectional scaling to the combined factor before ranking.
    # This ensures the final factor's distribution is well-behaved for ranking, mitigating potential outliers.
    # Note: `SCALE` is used here for consistency with the parent, though `RANK` implicitly handles scaling.
    scaled_combined_factor = SCALE(combined_factor)

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(scaled_combined_factor)