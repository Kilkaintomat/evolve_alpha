from __future__ import annotations

import pandas as pd

from helper import RANK, SIGN, DELTA, TS_MEAN, REGBETA, TS_SUM, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters ---
    # Tunable window for beta calculation to capture different market cycle lengths
    beta_window = 200 # Adjusted from 250 to 200 for potential increased responsiveness, as seen in Parent 1's child d083.

    # Tunable windows for residual momentum to capture different momentum horizons
    mom_resid_long_window = 252 # Adjusted from 252, keeping the longer lookback for annual momentum
    mom_resid_short_window = 21 # Adjusted from 21, keeping the shorter lookback for monthly reversal

    # Tunable windows for OBV slope calculation and normalization
    obv_delta_window = 10 # Tunable window for the DELTA in OBV, exploring responsiveness
    obv_std_window = 10 # Tunable window for the standard deviation in OBV normalization, exploring sensitivity

    # Tunable weights for combining normalized factors. Addressing rigid equal weighting.
    w_obv_slope = 1.0 # Tunable weight for OBV slope factor
    w_mom_resid = 1.0 # Tunable weight for residual momentum factor

    # --- OBV Slope Factor Calculation ---
    px = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vol = panel["volume"].unstack("secid")  # Volume in shares
    # OBV: volume flow based on price change direction. Using a small epsilon for fillna.
    # This ensures that missing volume data doesn't introduce zero values that could cause issues or misinterpretations
    # while still allowing for a 'no movement' scenario.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0001)).cumsum() # OBV: volume with sign of daily price change, cumulative
    # To capture momentum, calculate a slope of OBV over a tunable window.
    # Normalize OBV slope by its own standard deviation over a tunable window to account for its volatility.
    # This makes the signal more robust to periods of high/low OBV volatility.
    # The fixed constant '21.0' is removed from the divisor, making normalization more adaptive.
    obv_slope = DELTA(obv, obv_delta_window) / (TS_STD(obv, obv_std_window).fillna(0.0001)) # OBV slope, normalized by OBV's std dev over tunable window

    # --- Residual Momentum Factor Calculation ---
    ret = panel["ret"].unstack("secid")  # Daily total returns of securities
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # Daily return of IMOEX (same for all securities on a given day)
    # Calculate rolling beta of each security against the market over a tunable window.
    beta = REGBETA(ret, mkt, beta_window)  # Rolling beta of each security to market over a tunable window
    # Calculate residual returns: security return minus yesterday's beta times market return.
    # This removes the market-wide component from the security's return.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))  # Residual: return minus yesterday's beta x market
    # Calculate 12-1 month momentum on residual returns using tunable windows.
    # This captures idiosyncratic momentum, excluding the latest month to avoid short-term reversal effects.
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)  # Sum of residuals over a longer window minus shorter window

    # --- Combine and Rank Factors ---
    # Rank both factors cross-sectionally. NaN values abstain from ranking.
    ranked_obv_slope = RANK(obv_slope)
    ranked_mom_resid = RANK(mom_resid)

    # Combine the two ranked factors with tunable weights. This creates a blended signal with flexible contributions.
    # This addresses the 'combined_factor_weighting' insight by allowing non-equal contributions.
    combined_factor = (w_obv_slope * ranked_obv_slope + w_mom_resid * ranked_mom_resid)

    return combined_factor