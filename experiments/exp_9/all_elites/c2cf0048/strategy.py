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
    open_px = panel["open"].unstack("secid") # open prices for vwap factor
    high_px = panel["high"].unstack("secid") # high prices for vwap factor
    low_px = panel["low"].unstack("secid")  # low prices for vwap factor
    vwap_px = panel["vwap"].unstack("secid") # vwap for vwap factor

    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()

    # Calculate OBV slope over obv_slope_window days, normalized by the obv_mean_vol_window-day standard deviation of volume.
    # This aims to identify persistent volume accumulation/distribution and is now more adaptable with tunable windows.
    # Normalizing by TS_STD makes the signal more robust to vol spikes, addressing the 'fragile' insight.
    obv_slope = DELTA(obv, obv_slope_window) / TS_STD(vol, obv_mean_vol_window)

    # --- Price Path Quality Factor ---
    # Calculate R-squared of the log-price path against time over price_path_r2_window days.
    # This measures the linearity and quality of the price trend using log-prices directly, as suggested by the 'fragile' insight.
    price_path_r2 = px.rolling(window=price_path_r2_window).apply(
        lambda x: np.corrcoef(LOG(x).dropna(), np.arange(len(x)))[0, 1]**2 if len(x) > 1 else np.nan,
        raw=False
    )

    # --- Price-Volume Correlation Factor ---
    # Calculate the correlation between log-price changes and log-volume changes.
    # This new factor captures the relationship between price movement and trading activity.
    price_volume_corr = CORR(LOG(px).diff(), LOG(vol.fillna(0.0)).diff(), corr_window)

    # --- VWAP Pressure Factor (new factor exploration) ---
    # This factor measures the difference between VWAP and close price, normalized by daily range.
    # It aims to capture intraday buying/selling pressure, leveraging 'vwap' as suggested by the 'beneficial' insight.
    # (high_px - low_px).replace(0, np.nan) prevents division by zero for zero range days.
    vwap_pressure = (vwap_px - px) / (high_px - low_px).replace(0, np.nan)

    # --- Factor Combination ---
    # Normalize factors using ZSCORE to put them on a comparable scale.
    # This ensures neither factor dominates the combined signal due to magnitude differences.
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_price_path_r2 = ZSCORE(price_path_r2)
    normalized_price_volume_corr = ZSCORE(price_volume_corr)
    normalized_vwap_pressure = ZSCORE(vwap_pressure) # Normalize the new vwap pressure factor

    # Combine the normalized factors additively.
    # Combining distinct drivers of alpha (residual momentum, volume flow, trend quality, price-volume interaction, and VWAP pressure)
    # should lead to a more robust and higher-performing overall factor.
    combined_factor = normalized_mom_resid + normalized_obv_slope + normalized_price_path_r2 + normalized_price_volume_corr + normalized_vwap_pressure

    # Apply cross-sectional scaling to the combined factor before ranking.
    # This ensures the final factor's distribution is well-behaved for ranking, mitigating potential outliers.
    scaled_combined_factor = SCALE(combined_factor)

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(scaled_combined_factor)