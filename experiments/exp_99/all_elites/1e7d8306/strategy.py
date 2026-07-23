from __future__ import annotations

import pandas as pd

from helper import RANK, SIGN, DELTA, TS_MEAN, REGBETA, TS_SUM, TS_STD, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- OBV Slope Factor Calculation (from Seed #29) ---
    px = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vol = panel["volume"].unstack("secid")  # Volume in shares
    # OBV: volume flow based on price change direction. Using a small epsilon for fillna.
    # This ensures that missing volume data doesn't introduce zero values that could cause issues or misinterpretations
    # while still allowing for a 'no movement' scenario.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0001)).cumsum()  # OBV: volume with sign of daily price change, cumulative
    # To capture momentum, calculate a monthly slope of OBV.
    # Normalize OBV slope by its own standard deviation over a 10-day window to account for its volatility.
    # This makes the signal more robust to periods of high/low OBV volatility, and increases responsiveness.
    obv_slope = DELTA(obv, 21) / (10.0 * TS_STD(obv, 10).fillna(0.0001))  # Monthly OBV slope, normalized by OBV's std dev over 10 days

    # --- Residual Momentum Factor Calculation (from Seed #4) ---
    ret = panel["ret"].unstack("secid")  # Daily total returns of securities
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # Daily return of IMOEX (same for all securities on a given day)
    # Calculate rolling annual beta of each security against the market.
    beta = REGBETA(ret, mkt, 250)  # Rolling annual beta of each security to market
    # Calculate residual returns: security return minus yesterday's beta times market return.
    # This removes the market-wide component from the security's return.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))  # Residual: return minus yesterday's beta x market
    # Calculate 12-1 month momentum on residual returns, with a shorter 10-day exclusion window.
    # This captures idiosyncratic momentum, excluding the latest 10 days to avoid short-term reversal effects and improve responsiveness.
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 10)  # Sum of residuals over a year minus last 10 days (12-0.5 momentum)

    # --- Parkinson's Range Volatility Factor --- 
    # This factor captures volatility using the high and low prices within a bar, which can be more efficient than close-to-close volatility.
    # It's a measure of price path quality and microstructure.
    high = panel["high"].unstack("secid") # Daily high price
    low = panel["low"].unstack("secid")   # Daily low price
    # Calculate (high - low) / (high + low) to normalize the range for comparison across different price levels.
    # Use a small epsilon to avoid division by zero if high+low is 0 (unlikely for prices).
    range_ratio = (high - low) / (high + low + 0.0001) 
    # Calculate the mean range ratio over a 21-day window to smooth the signal.
    range_volatility = TS_MEAN(range_ratio, 21) # 21-day average of normalized range (Parkinson's volatility proxy)

    # --- Combine and Rank Factors ---
    # Rank both factors cross-sectionally. NaN values abstain from ranking.
    ranked_obv_slope = RANK(obv_slope)
    ranked_mom_resid = RANK(mom_resid)
    # Z-score normalize the new range volatility factor to put it on a comparable scale.
    normalized_range_volatility = ZSCORE(range_volatility)

    # Combine the three factors by averaging their ranks (for OBV and momentum) and adding the normalized range volatility.
    # Averaging ranks is a simple, robust way to combine signals without complex weighting and potential overfitting.
    # The range volatility is added directly after Z-score normalization as it represents a different type of signal.
    combined_factor = (ranked_obv_slope + ranked_mom_resid) / 2 + normalized_range_volatility

    return combined_factor