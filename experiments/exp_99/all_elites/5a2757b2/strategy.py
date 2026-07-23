from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, LOG, CORR, SCALE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for all factors and combination ---
    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    w_mom_resid = 1.0   # Tunable weight for residual momentum
    w_obv_slope = 1.0   # Tunable weight for OBV slope
    w_price_path_r2 = 1.0 # Tunable weight for price path R-squared
    w_price_volume_corr = 1.0 # Tunable weight for price-volume correlation
    w_illiq = 1.0       # Tunable weight for the residual illiquidity factor
    w_overnight_change = 1.0 # Tunable weight for the new overnight price change factor

    # DECAYLINEAR windows. Tunable for signal smoothing responsiveness.
    dl_win_mom_resid = 25 # Tunable DECAYLINEAR window for residual momentum
    dl_win_obv_slope = 10 # Tunable DECAYLINEAR window for OBV slope
    dl_win_price_path_r2 = 5 # Tunable DECAYLINEAR window for price path R-squared
    dl_win_price_volume_corr = 5 # Tunable DECAYLINEAR window for price-volume correlation
    dl_win_illiq_factor = 5 # Tunable DECAYLINEAR window for illiquidity factor
    dl_win_overnight_change = 5 # Tunable DECAYLINEAR window for overnight price change

    # Various factor specific window parameters
    beta_window = 90  # Window for rolling beta calculation, made tunable
    mom_resid_long_window = 252 # Long window for residual momentum, made tunable
    mom_resid_short_window = 21 # Short window for residual momentum, made tunable
    obv_slope_window = 42 # Window for OBV delta to calculate slope, made tunable
    obv_mean_vol_window = 126 # Window for mean volume normalization, made tunable
    price_path_r2_window = 63 # Window for price path R-squared calculation, made tunable
    corr_window = 21 # Window for price-volume correlation, made tunable
    illiq_mean_window = 42 # Window for Amihud-like illiquidity factor

    # --- Data Unstacking ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    open_px = panel["open"].unstack("secid") # open prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    value = panel["value"].unstack("secid") # daily turnover in rubles

    # --- Residual Momentum Factor (from Parent 1) ---
    # Calculate rolling beta of each stock to the market
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over tunable long window minus short window.
    # This captures the longer-term trend while avoiding short-term reversals.
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor (from Parent 1) ---
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Calculate OBV slope over obv_slope_window days, normalized by the obv_mean_vol_window-day mean volume.
    obv_slope = DELTA(obv, obv_slope_window) / TS_MEAN(vol, obv_mean_vol_window)

    # --- Price Path Quality Factor (from Parent 2) ---
    # Calculate R-squared of the log-return path against time over price_path_r2_window days.
    # This measures the linearity and quality of the price trend using log-returns.
    price_path_r2 = px.rolling(window=price_path_r2_window).apply(lambda x: np.corrcoef(LOG(x).diff(1).dropna(), np.arange(len(x)-1))[0, 1]**2 if len(x) > 1 else np.nan, raw=False)

    # --- Price-Volume Correlation Factor (from Parent 2) ---
    # Calculate the correlation between log-price changes and log-volume changes.
    price_volume_corr = CORR(LOG(px).diff(), LOG(vol.fillna(0.0)).diff(), corr_window)

    # --- Residual Illiquidity (Amihud-like) Factor (from Parent 1) ---
    # This factor aims to capture idiosyncratic illiquidity, leveraging residual returns
    # and normalizing by trading value. High values indicate higher illiquidity.
    abs_resid_ret = resid.abs()
    # Amihud-like illiquidity: absolute residual return divided by value, smoothed over illiq_mean_window days.
    # Replace zero values with a small number to avoid division by zero errors.
    illiq_factor = TS_MEAN(abs_resid_ret.div(value.where(value > 0).replace(0, 1e-9)), illiq_mean_window)

    # --- New Factor: Overnight Price Change ---
    # This factor captures the price change from previous close to today's open, scaled logarithmically.
    # It aims to exploit information revealed overnight that is not fully captured by daily returns.
    overnight_change = LOG(open_px) - LOG(px.shift(1))

    # --- Factor Normalization and Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale.
    # This ensures neither factor dominates the combined signal due to magnitude differences.
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_price_path_r2 = ZSCORE(price_path_r2)
    normalized_price_volume_corr = ZSCORE(price_volume_corr)
    normalized_illiq = ZSCORE(illiq_factor)
    normalized_overnight_change = ZSCORE(overnight_change)

    # Combine the normalized factors with explicit tunable weights and DECAYLINEAR smoothing.
    # Explicit weights allow for tuning the contribution of each factor, improving flexibility.
    combined_factor = (
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, dl_win_mom_resid) +
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, dl_win_obv_slope) +
        w_price_path_r2 * DECAYLINEAR(normalized_price_path_r2, dl_win_price_path_r2) +
        w_price_volume_corr * DECAYLINEAR(normalized_price_volume_corr, dl_win_price_volume_corr) +
        w_illiq * DECAYLINEAR(normalized_illiq, dl_win_illiq_factor) +
        w_overnight_change * DECAYLINEAR(normalized_overnight_change, dl_win_overnight_change)
    )

    # Apply cross-sectional scaling to the combined factor before ranking.
    # This ensures the final factor's distribution is well-behaved for ranking, mitigating potential outliers.
    scaled_combined_factor = SCALE(combined_factor)

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(scaled_combined_factor)