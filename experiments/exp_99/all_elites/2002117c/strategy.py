from __future__ import annotations

import pandas as pd
import numpy as np # Import numpy for correlation coefficient

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, LOG, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters for various factor components
    beta_window = 200  # Window for rolling beta calculation, increased to capture longer-term market sensitivity based on 'window_parameter_tuning' insight.
    mom_resid_long_window = 252 # Long window for residual momentum, kept at successful value.
    mom_resid_short_window = 21 # Short window for residual momentum, kept at successful value.
    obv_slope_window = 42 # Window for OBV delta to calculate slope, kept at successful value.
    obv_mean_vol_window = 20 # Window for mean volume normalization, shortened for responsiveness based on 'window_parameter_tuning' insight.
    price_path_r2_window = 63 # Window for price path R-squared calculation, kept at successful value.
    corr_window = 21 # Window for price-volume correlation, kept at successful value.

    # Tunable weights for factor combination, addressing 'factor_combination_weighting' insight.
    # These allow the evolutionary process to discover optimal contributions from each factor.
    w_mom_resid = 1.0
    w_obv_slope = 1.0
    w_price_path_r2 = 1.0
    w_price_volume_corr = 1.0
    w_overnight_gap_ratio = 1.0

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
    # Calculate R-squared of the log-return path against time over price_path_r2_window days.
    # This measures the linearity and quality of the price trend using log-returns instead of log-prices.
    price_path_r2 = px.rolling(window=price_path_r2_window).apply(lambda x: np.corrcoef(LOG(x).diff(1).dropna(), np.arange(len(x)-1))[0, 1]**2 if len(x) > 1 else np.nan, raw=False)

    # --- Price-Volume Correlation Factor ---
    # Calculate the correlation between log-price changes and log-volume changes.
    # This new factor captures the relationship between price movement and trading activity.
    price_volume_corr = CORR(LOG(px).diff(), LOG(vol.fillna(0.0)).diff(), corr_window)

    # --- New Factor: Overnight Gap Ratio ---
    # Captures the relationship between the previous day's close and today's open, as a return.
    # Addresses 'overnight_gap_ratio_definition' insight by using a direct return calculation.
    open_px = panel["open"].unstack("secid") # Daily open price
    close_px = panel["close"].unstack("secid") # Daily close price
    overnight_gap_ratio_factor = open_px / SHIFT(close_px, 1) - 1

    # --- Factor Combination ---
    # Normalize factors using ZSCORE to put them on a comparable scale.
    # This ensures neither factor dominates the combined signal due to magnitude differences.
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_price_path_r2 = ZSCORE(price_path_r2)
    normalized_price_volume_corr = ZSCORE(price_volume_corr)
    normalized_overnight_gap_ratio = ZSCORE(overnight_gap_ratio_factor)

    # Combine the normalized factors with tunable weights.
    # This addresses the 'factor_combination_weighting' insight by allowing evolutionary tuning.
    combined_factor = (
        w_mom_resid * normalized_mom_resid +
        w_obv_slope * normalized_obv_slope +
        w_price_path_r2 * normalized_price_path_r2 +
        w_price_volume_corr * normalized_price_volume_corr +
        w_overnight_gap_ratio * normalized_overnight_gap_ratio
    )

    # Apply cross-sectional Z-scoring to the combined factor.
    # This explicitly standardizes the factor's distribution.
    # The final RANK was removed, addressing the 'redundant_zscore_and_rank' insight.
    final_factor = ZSCORE(combined_factor)

    # Return the z-scored combined factor directly.
    return final_factor