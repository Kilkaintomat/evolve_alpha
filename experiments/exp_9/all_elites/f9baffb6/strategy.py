from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, REGBETA, TS_SUM, ZSCORE, EMA, DELTA, SIGN, LOG, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Inputs ---
    adj_close = panel["adj_close"].unstack("secid")  # Adjusted close prices for momentum-like calculations
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    volume = panel["volume"].unstack("secid")  # Trading volume in shares
    value = panel["value"].unstack("secid")    # Ruble turnover on the bar

    # --- Tunable Parameters ---
    # Tunable window for REGBETA to adapt to market conditions
    beta_window = 90 # Reduced from 126 to explore shorter-term beta sensitivity
    # Tunable long window for residual momentum, captures longer-term trends
    long_mom_window = 90 # Reduced from 126 to align with beta window and potentially faster trends
    # Tunable short window for residual momentum, avoids short-term reversals
    short_mom_window = 15 # Reduced from 21 to capture quicker short-term momentum
    # Tunable short EMA window for recent volume activity
    ema_vol_short_window = 10
    # Tunable long EMA window for longer-term volume activity
    ema_vol_long_window = 50
    # Tunable short EMA window for recent value activity
    ema_val_short_window = 10
    # Tunable long EMA window for longer-term value activity
    ema_val_long_window = 50
    # Tunable window for path quality R-squared calculation
    path_quality_window = 63 # A common window for trend analysis

    # --- Residual Momentum Factor ---
    # Calculate rolling beta of each stock to the market over `beta_window` days
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over a longer window
    # minus the sum over a shorter window to capture longer-term trends.
    mom_resid = TS_SUM(resid, long_mom_window) - TS_SUM(resid, short_mom_window)

    # --- Volume and Value Pressure Factor ---
    # Calculate EMA of volume to capture short-term and long-term liquidity trends
    ema_vol_short = EMA(volume, ema_vol_short_window)
    ema_vol_long = EMA(volume, ema_vol_long_window)
    # Calculate EMA of value to capture short-term and long-term turnover trends
    ema_val_short = EMA(value, ema_val_short_window)
    ema_val_long = EMA(value, ema_val_long_window)

    # Volume pressure: ratio of short-term to long-term EMA volume
    volume_pressure = ema_vol_short / ema_vol_long
    # Value pressure: ratio of short-term to long-term EMA value
    value_pressure = ema_val_short / ema_val_long

    # --- Path Quality Factor ---
    # Calculate the log of adjusted close prices
    log_px = LOG(adj_close)
    # Create a series representing time (window index)
    time_series = pd.Series(np.arange(path_quality_window), index=range(path_quality_window))
    
    # Function to calculate R-squared for a given series
    # This performs a simple linear regression within a rolling window to get R^2.
    def calculate_r_squared(series):
        if len(series) < 2 or series.std() == 0: # Handle insufficient data or constant series
            return np.nan
        # Create an ordinal index for the series within the window for regression
        x = np.arange(len(series))
        # Calculate slope and intercept using basic formulas for efficiency
        n = len(x)
        sum_x = np.sum(x)
        sum_y = np.sum(series)
        sum_xy = np.sum(x * series)
        sum_x2 = np.sum(x**2)
        
        # Avoid division by zero if all x values are the same (should not happen with arange)
        if (n * sum_x2 - sum_x**2) == 0:
            return np.nan
        
        # Slope and Intercept
        b = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x**2)
        a = (sum_y - b * sum_x) / n
        
        # R-squared calculation
        ss_total = np.sum((series - series.mean())**2)
        # Avoid division by zero if ss_total is zero (constant series)
        if ss_total == 0:
            return np.nan
        
        y_pred = a + b * x
        ss_residual = np.sum((series - y_pred)**2)
        r_squared = 1 - (ss_residual / ss_total)
        
        # Return R-squared multiplied by the sign of the slope for directional trend quality
        return r_squared * np.sign(b)

    # Apply the R-squared calculation rolling over the log prices
    path_quality = log_px.rolling(path_quality_window).apply(calculate_r_squared, raw=False)

    # --- Factor Combination ---
    # Normalize all sub-factors using ZSCORE to put them on a comparable scale
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_volume_pressure = ZSCORE(volume_pressure)
    normalized_value_pressure = ZSCORE(value_pressure)
    normalized_path_quality = ZSCORE(path_quality)

    # Combine the normalized factors. Each component is Z-scored to have equal weight.
    combined_factor = (
        normalized_mom_resid +
        normalized_volume_pressure +
        normalized_value_pressure +
        normalized_path_quality
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)