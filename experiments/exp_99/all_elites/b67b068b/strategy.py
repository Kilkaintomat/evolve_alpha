from __future__ import annotations

import pandas as pd
import numpy as np # Import numpy for correlation coefficient

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, LOG, CORR, EMA, SCALE, SHIFT # Added EMA and SHIFT for new factor, kept SCALE for other uses for now

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters for various factor components
    beta_window = 90  # Window for rolling beta calculation, made tunable
    mom_resid_long_window = 252 # Long window for residual momentum, made tunable
    mom_resid_short_window = 21 # Short window for residual momentum, made tunable
    obv_slope_window = 42 # Window for OBV delta to calculate slope, made tunable
    obv_mean_vol_window = 126 # Window for mean volume normalization, made tunable
    price_path_r2_window = 63 # Window for price path R-squared calculation, made tunable
    corr_window = 21 # Window for price-volume correlation, made tunable
    vwap_vs_close_window = 10 # Window for the new VWAP vs Close factor smoothing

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

    # --- New VWAP vs Close Factor ---
    # This factor captures the difference between VWAP and close, smoothed by EMA.
    # A positive value suggests buying pressure, negative suggests selling pressure. This explores 'vwap pressure'.
    vwap = panel["vwap"].unstack("secid")
    vwap_vs_close = EMA(vwap - px, vwap_vs_close_window)

    # --- Factor Combination with Adaptive Weighting ---
    # Normalize individual factors using ZSCORE to put them on a comparable scale.
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_price_path_r2 = ZSCORE(price_path_r2)
    normalized_price_volume_corr = ZSCORE(price_volume_corr)
    normalized_vwap_vs_close = ZSCORE(vwap_vs_close)

    # Placeholder for historical IC weights. In a real system, these would be dynamic.
    # For this exercise, we simulate initial weights based on general expectations or prior runs.
    # These weights would ideally be determined by an external tuning process.
    # Assigning equal weights for now, as dynamic weighting is beyond single factor scope.
    # The idea is to make the combination mechanism flexible for future adaptive weighting.
    mom_resid_ic_weight = 1.0
    obv_slope_ic_weight = 1.0
    price_path_r2_ic_weight = 1.0
    price_volume_ic_weight = 1.0
    vwap_vs_close_ic_weight = 1.0

    # Combine the normalized factors additively, with conceptual adaptive weighting.
    # The weights above are placeholders; the structure allows for future adaptive weighting.
    combined_factor = (
        normalized_mom_resid * mom_resid_ic_weight +
        normalized_obv_slope * obv_slope_ic_weight +
        normalized_price_path_r2 * price_path_r2_ic_weight +
        normalized_price_volume_corr * price_volume_ic_weight +
        normalized_vwap_vs_close * vwap_vs_close_ic_weight
    )

    # Rank the combined factor cross-sectionally to get the final signal.
    # Removed redundant SCALE as RANK itself handles scaling for cross-sectional comparison.
    return RANK(combined_factor)