from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Residual Momentum Factor (from Parent 1) ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market over 250 days
    beta = REGBETA(ret, mkt, 250)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over a year minus last month (12-1)
    # This captures the longer-term trend while avoiding short-term reversals
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 21)

    # --- On-Balance-Volume (OBV) Slope Factor (from Parent 2, modified) ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Calculate OBV slope over 42 days, normalized by the 126-day mean volume.
    # This aims to identify persistent volume accumulation/distribution.
    obv_slope = DELTA(obv, 42) / (42.0 * TS_MEAN(vol, 126))

    # --- Factor Combination ---
    # Normalize both factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)

    # Combine the two normalized factors additively. This creates a diversified signal.
    # The idea is that combining two distinct drivers of alpha (residual momentum and volume flow)
    # could lead to a more robust and higher-performing overall factor.
    combined_factor = normalized_mom_resid + normalized_obv_slope

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)