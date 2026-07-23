from __future__ import annotations

import pandas as pd
import numpy as np # Import numpy for correlation coefficient

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, LOG, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters for various factor components
    beta_window = 90  # Window for rolling beta calculation, made tunable
    mom_resid_long_window = 252 # Long window for residual momentum, made tunable
    mom_resid_short_window = 21 # Short window for residual momentum, made tunable
    obv_slope_window = 42 # Window for OBV delta to calculate slope, made tunable
    obv_mean_vol_window = 126 # Window for mean volume normalization, made tunable
    price_path_r2_window = 63 # Window for price path R-squared calculation, made tunable
    beta_value_corr_window = 60 # Window for beta-to-value correlation, new tunable parameter
    vol_value_price_change_window = 21 # New tunable parameter for Volume to Value Price Change Ratio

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

    # Calculate OBV slope over obv_slope_window days, normalized by the obv_mean_vol_window-day mean volume.
    # This aims to identify persistent volume accumulation/distribution and is now more adaptable with tunable windows.
    obv_slope = DELTA(obv, obv_slope_window) / TS_MEAN(vol, obv_mean_vol_window)

    # --- Price Path Quality Factor ---
    # Calculate R-squared of the log-price path against time over price_path_r2_window days.
    # This measures the linearity and quality of the price trend. The log transformation is now applied within the rolling window.
    price_path_r2 = px.rolling(window=price_path_r2_window).apply(lambda x: np.corrcoef(LOG(x), np.arange(len(x)))[0, 1]**2, raw=False)

    # --- Beta-to-Value Correlation Factor ---
    # This factor captures the correlation between a stock's market beta and its trading value. A new mechanism to diversify alpha sources.
    value = panel["value"].unstack("secid") # Daily trading value (rubles)
    # Calculate rolling correlation between beta and trading value.
    beta_value_corr = CORR(beta, value, beta_value_corr_window)

    # --- Volume to Value Price Change Ratio Factor ---
    # A new factor that combines volume, value, and price changes.
    # It measures the ratio of volume to value relative to price changes, indicating conviction behind moves.
    vol_to_value_ratio = vol / value.replace([np.inf, -np.inf], np.nan)
    price_change = DELTA(px, 1)
    # We take the product of recent price change and a smoothed volume-to-value ratio.
    # This aims to capture significant price movements supported by strong trading activity relative to the market value.
    # Normalizing vol_to_value_ratio with ZSCORE helps in cross-sectional comparison before multiplication.
    vol_value_price_change = price_change * ZSCORE(TS_MEAN(vol_to_value_ratio, vol_value_price_change_window))


    # --- Factor Combination ---
    # Normalize factors using ZSCORE to put them on a comparable scale.
    # This ensures neither factor dominates the combined signal due to magnitude differences.
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_price_path_r2 = ZSCORE(price_path_r2)
    normalized_beta_value_corr = ZSCORE(beta_value_corr)
    normalized_vol_value_price_change = ZSCORE(vol_value_price_change) # Normalize the new factor

    # Combine the five normalized factors additively.
    # Combining distinct drivers of alpha (residual momentum, volume flow, trend quality,
    # beta-to-value relation, and volume-value price change) should lead to a more robust
    # and higher-performing overall factor.
    combined_factor = normalized_mom_resid + normalized_obv_slope + normalized_price_path_r2 + \
                      normalized_beta_value_corr + normalized_vol_value_price_change

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)