from __future__ import annotations

import pandas as pd
import numpy as np # Import numpy for standard deviation

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, TS_STD, SHIFT, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters ---
    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    w_mom_resid = 1.05  # Tunable weight for residual momentum
    w_obv_slope = 0.95  # Tunable weight for OBV slope
    w_vol_ratio = 1.0   # Tunable weight for log volume ratio
    w_illiq = 1.0       # Tunable weight for the new illiquidity factor
    w_overnight_intraday = 1.0 # Tunable weight for the original overnight/intraday factor
    w_lead_lag = 1.0 # Tunable weight for cross-sectional lead-lag factor
    w_overnight_intraday_diff = 1.0 # Tunable weight for the new overnight/intraday difference factor

    # DECAYLINEAR windows. Tunable for signal smoothing responsiveness.
    dl_win_mom_resid = 25 # Tunable DECAYLINEAR window for residual momentum
    dl_win_vol_ratio = 5
    dl_win_obv_slope = 10 # New DECAYLINEAR window for OBV slope
    dl_win_illiq_factor = 5 # New DECAYLINEAR window for illiquidity factor
    dl_win_overnight_intraday = 5 # New DECAYLINEAR window for overnight/intraday factor
    dl_win_lead_lag = 5 # Decay window for the cross-sectional lead-lag factor
    dl_win_overnight_intraday_diff = 5 # Decay window for the new overnight/intraday difference factor

    # OBV normalization window. Tunable for OBV slope sensitivity.
    obv_norm_win = 42
    # Residual momentum window parameters
    mom_resid_long_window = 252 # Tunable long window for residual momentum
    mom_resid_short_window = 21 # Tunable short window for residual momentum

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market. Adjusted window to 200 days.
    beta = REGBETA(ret, mkt, 200)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum using a ratio of mean residual returns over long and short windows
    # This provides a different perspective on momentum by comparing average performance.
    mom_resid = TS_MEAN(resid, mom_resid_long_window) / TS_MEAN(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Calculate OBV slope over 'obv_norm_win' days, normalized by a tunable window times the 126-day mean volume.
    # This aims to identify persistent volume accumulation/distribution and allows for tuning the normalization.
    obv_slope = DELTA(obv, obv_norm_win) / (obv_norm_win * TS_MEAN(vol, 126))

    # --- Log Volume Ratio Factor ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    log_vol_short = LOG(TS_SUM(vol, 20)) # Log of 20-day cumulative volume
    log_vol_long = LOG(TS_SUM(vol, 60))  # Log of 60-day cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long # Ratio of short-term to long-term log volume

    # --- New Factor: Residual Illiquidity (Amihud-like) ---
    # This factor aims to capture idiosyncratic illiquidity, leveraging residual returns
    # and normalizing by trading volume. High values indicate higher illiquidity.
    value = panel["value"].unstack("secid") # daily turnover in rubles
    # Calculate absolute residual returns for illiquidity measure
    abs_resid_ret = resid.abs()
    # Amihud-like illiquidity: absolute residual return divided by value, smoothed over 42 days.
    # Use .clip(lower=1e-9) for numerical stability to avoid division by zero errors.
    illiq_factor = TS_MEAN(abs_resid_ret.div(value.clip(lower=1e-9)), 42)

    # --- New Factor: Overnight vs. Intraday Price Movement ---
    # This factor captures the relative strength of overnight gaps vs. intraday moves.
    # It can indicate reversals if intraday moves consistently counter overnight gaps or vice-versa.
    op = panel["open"].unstack("secid")
    cl = panel["close"].unstack("secid")

    # Calculate overnight return (gap) and intraday return
    # Add a small epsilon to the denominator to prevent division by zero.
    overnight_ret = op / (cl.shift(1) + 1e-9) - 1
    intraday_ret = cl / op - 1
    # Calculate a volatility measure for normalization
    volatility = TS_STD(ret, 20) # 20-day standard deviation of daily returns
    # Combine overnight and intraday returns, normalized by volatility to handle different price scales.
    # Add a small epsilon to volatility to avoid division by zero.
    overnight_intraday_factor = (overnight_ret - intraday_ret) / (volatility + 1e-9)

    # --- New Factor: Cross-sectional Lead-Lag (Volume-Market Return Correlation) ---
    # This factor attempts to capture a lead-lag relationship between a stock's returns
    # and the market's past performance, normalized by volume.
    # Use 5-day return for stocks and 20-day lagged return for market
    stock_short_ret = TS_SUM(ret, 5)
    market_long_ret_lagged = SHIFT(TS_SUM(mkt, 20), 5) # Lag market return by 5 days
    # Calculate correlation cross-sectionally for each stock with the lagged market return
    # Using a 20-day window for the correlation calculation
    lead_lag_factor = CORR(stock_short_ret, market_long_ret_lagged, 20)

    # --- New Factor: Normalized Overnight vs Intraday Return Difference ---
    # This factor aims to capture the difference between the normalized overnight and intraday components.
    normalized_overnight_ret = ZSCORE(overnight_ret)
    normalized_intraday_ret = ZSCORE(intraday_ret)
    overnight_intraday_diff_factor = normalized_overnight_ret - normalized_intraday_ret

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = ZSCORE(illiq_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor) # Normalize the original overnight/intraday factor
    normalized_lead_lag = ZSCORE(lead_lag_factor)
    normalized_overnight_intraday_diff = ZSCORE(overnight_intraday_diff_factor) # Normalize the new difference factor

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
    # Explicit weights allow for tuning the contribution of each factor, improving flexibility.
    combined_factor = (
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, dl_win_mom_resid) +
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, dl_win_obv_slope) + # OBV now decayed
        w_vol_ratio * DECAYLINEAR(normalized_vol_ratio, dl_win_vol_ratio) +
        w_illiq * DECAYLINEAR(normalized_illiq, dl_win_illiq_factor) + # New illiquidity factor added
        w_overnight_intraday * DECAYLINEAR(normalized_overnight_intraday, dl_win_overnight_intraday) + # Original overnight/intraday factor added
        w_lead_lag * DECAYLINEAR(normalized_lead_lag, dl_win_lead_lag) + # Lead-lag factor added
        w_overnight_intraday_diff * DECAYLINEAR(normalized_overnight_intraday_diff, dl_win_overnight_intraday_diff) # New overnight/intraday difference factor added
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)