from __future__ import annotations

import pandas as pd

from helper import RANK, SIGN, DELTA, TS_MEAN, REGBETA, TS_SUM, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- OBV Slope Factor Calculation (from Seed #29) ---
    px = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vol = panel["volume"].unstack("secid")  # Volume in shares
    # OBV: volume flow based on price change direction. Using a small epsilon for fillna.
    # This ensures that missing volume data doesn't introduce zero values that could cause issues or misinterpretations
    # while still allowing for a 'no movement' scenario.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0001)).cumsum() # OBV: volume with sign of daily price change, cumulative
    # To capture momentum, calculate a monthly slope of OBV.
    # Normalize OBV slope by its own standard deviation over a 21-day window to account for its volatility.
    # This makes the signal more robust to periods of high/low OBV volatility.
    # Changed OBV slope normalization to use TS_STD(obv, 21) instead of TS_STD(ret, 21) for consistency with OBV's nature.
    # Added a small epsilon to prevent division by zero if TS_STD(obv, 21) is zero.
    obv_slope = DELTA(obv, 21) / (21.0 * TS_STD(obv, 21).fillna(0.0001).replace(0, 1e-9)) # Monthly OBV slope, normalized by OBV's std dev

    # --- Residual Momentum Factor Calculation (from Seed #4) ---
    ret = panel["ret"].unstack("secid")  # Daily total returns of securities
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # Daily return of IMOEX (same for all securities on a given day)
    # Calculate rolling annual beta of each security against the market.
    beta = REGBETA(ret, mkt, 250)  # Rolling annual beta of each security to market
    # Calculate residual returns: security return minus yesterday's beta times market return.
    # This removes the market-wide component from the security's return.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))  # Residual: return minus yesterday's beta x market
    # Calculate 12-1 month momentum on residual returns.
    # This captures idiosyncratic momentum, excluding the latest month to avoid short-term reversal effects.
    # Adjusted short-term momentum window from 21 to 10 to further reduce short-term reversal impact.
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 10)  # Sum of residuals over a year minus last ~2 weeks (12-1 momentum)

    # --- Combine and Rank Factors ---
    # Rank both factors cross-sectionally. NaN values abstain from ranking.
    ranked_obv_slope = RANK(obv_slope)
    ranked_mom_resid = RANK(mom_resid)

    # Combine the two ranked factors by averaging. This creates a blended signal.
    # Averaging ranks is a simple, robust way to combine signals without complex weighting and potential overfitting.
    combined_factor = (ranked_obv_slope + ranked_mom_resid) / 2

    return combined_factor