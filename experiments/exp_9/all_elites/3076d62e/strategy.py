from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, ZSCORE, EMA, DELTA, SIGN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Inputs ---
    adj_close = panel["adj_close"].unstack("secid")  # Adjusted close prices for momentum-like calculations
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    volume = panel["volume"].unstack("secid")  # Trading volume in shares
    value = panel["value"].unstack("secid")    # Ruble turnover on the bar
    high = panel["high"].unstack("secid")      # Daily high price for range volatility
    low = panel["low"].unstack("secid")        # Daily low price for range volatility
    open_px = panel["open"].unstack("secid")    # Daily open price for range volatility

    # --- Residual Momentum Factor ---
    # Tunable window for REGBETA to adapt to market conditions
    beta_window = 126
    # Calculate rolling beta of each stock to the market over `beta_window` days
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Tunable long window for residual momentum, captures longer-term trends
    long_mom_window = 126
    # Tunable short window for residual momentum, avoids short-term reversals
    short_mom_window = 21
    # Calculate residual momentum: sum of residual returns over a longer window
    # minus the sum over a shorter window to capture longer-term trends.
    mom_resid = TS_SUM(resid, long_mom_window) - TS_SUM(resid, short_mom_window)

    # --- Volume and Value Pressure Factor ---
    # Tunable short EMA window for recent volume activity
    ema_vol_short_window = 10
    # Tunable long EMA window for longer-term volume activity
    ema_vol_long_window = 50
    # Calculate EMA of volume to capture short-term and long-term liquidity trends
    ema_vol_short = EMA(volume, ema_vol_short_window)
    ema_vol_long = EMA(volume, ema_vol_long_window)

    # Tunable short EMA window for recent value activity
    ema_val_short_window = 10
    # Tunable long EMA window for longer-term value activity
    ema_val_long_window = 50
    # Calculate EMA of value to capture short-term and long-term turnover trends
    ema_val_short = EMA(value, ema_val_short_window)
    ema_val_long = EMA(value, ema_val_long_window)

    # Volume pressure: ratio of short-term to long-term EMA volume
    volume_pressure = ema_vol_short / ema_vol_long
    # Value pressure: ratio of short-term to long-term EMA value
    value_pressure = ema_val_short / ema_val_long

    # --- Range Volatility Factor ---
    # Parkinson's range volatility (high-low)/(open+close)/2
    # This captures daily price path quality and volatility, adding a new mechanism.
    range_volatility = (high - low) / ((open_px + adj_close) / 2)
    # Tunable window for rolling mean of range volatility
    range_vol_window = 20
    # Calculate the rolling mean to smooth out daily fluctuations
    smooth_range_vol = range_volatility.rolling(range_vol_window).mean()

    # --- Factor Combination ---
    # Normalize all sub-factors using ZSCORE to put them on a comparable scale
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_volume_pressure = ZSCORE(volume_pressure)
    normalized_value_pressure = ZSCORE(value_pressure)
    normalized_range_vol = ZSCORE(smooth_range_vol)

    # Define tunable weights for each factor. Using 1.0 for simplicity and equal weighting.
    # This allows for the new range volatility factor to contribute.
    weight_mom_resid = 1.0
    weight_vol_pressure = 1.0
    weight_val_pressure = 1.0
    weight_range_vol = 1.0

    # Combine the normalized factors with equal weighting. This integrates the new range volatility factor.
    combined_factor = (
        normalized_mom_resid * weight_mom_resid +
        normalized_volume_pressure * weight_vol_pressure +
        normalized_value_pressure * weight_val_pressure +
        normalized_range_vol * weight_range_vol
    ) / 4.0 # Divide by the number of components to keep scale consistent

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)