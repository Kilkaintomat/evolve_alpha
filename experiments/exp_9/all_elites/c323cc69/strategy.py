from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, REGBETA, TS_MAX, TS_MEAN, TS_MIN, TS_SUM, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Residual Momentum Component ---
    # Daily total returns for each security
    ret = panel["ret"].unstack("secid")
    # Daily IMOEX return (same for all securities on a given day)
    mkt = panel["mkt_ret"].groupby(level="begin").first()
    # Rolling annual beta of each security to the market (250-day window for stability)
    beta = REGBETA(ret, mkt, 250)
    # Residual: return minus yesterday's beta multiplied by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Momentum: sum of residuals over a year minus the last month (252-day minus 21-day pattern)
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 21)
    # Cross-sectional Z-score of residual momentum for normalization
    zscore_mom_resid = ZSCORE(mom_resid)

    # --- On-Balance Volume (OBV) Component ---
    # Adjusted close prices
    adj_close = panel["adj_close"].unstack("secid")
    # Volume traded
    volume = panel["volume"].unstack("secid")
    # Price change (1-day delta for OBV calculation)
    price_delta = adj_close.diff(1)
    # Signed volume: volume * sign(price_delta)
    signed_volume = volume.mul(np.sign(price_delta))
    # On-Balance Volume: cumulative sum of signed volume, then sum over a short window
    # A 10-bar window aims to capture recent volume flow trends
    obv_slope = TS_SUM(signed_volume, 10)
    # Cross-sectional Z-score of OBV slope for normalization
    zscore_obv_slope = ZSCORE(obv_slope)

    # --- Corwin-Schultz Spread Component ---
    # Daily high and low prices
    hi = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    # Relative daily range
    hl = hi / lo
    # Log daily range
    lr = np.log(hl.where(hl > 0))
    # Sum of squared log ranges for two consecutive days (beta in original paper)
    beta_cs = lr**2 + lr.shift(1)**2
    # Two-day high to low range
    hl2 = TS_MAX(hi, 2) / TS_MIN(lo, 2)
    # Squared log of two-day range (gamma in original paper)
    gamma = np.log(hl2.where(hl2 > 0))**2
    # Corwin-Schultz constant
    k = 3.0 - 2.0 * np.sqrt(2.0)
    # Estimate of half-spread (alpha in original paper)
    alpha = (np.sqrt(2.0 * beta_cs) - np.sqrt(beta_cs)) / k - np.sqrt(gamma / k)
    # Effective spread calculation
    spread = 2.0 * (np.exp(alpha) - 1.0) / (np.exp(alpha) + 1.0)
    # Handle infinite values, clip negative spreads to zero as per original paper's intent
    spread = spread.replace([np.inf, -np.inf], np.nan).clip(lower=0.0)
    # The original factor had a negative RankIC, so we invert the spread for a positive relationship.
    # A higher spread (illiquidity) implies underperformance, so we want to short it.
    # Thus, we rank the negative of the spread to align with 'long high factor value'.
    zscore_spread = ZSCORE(-spread)

    # --- Combine the Z-scored factors ---
    # Summing Z-scored factors for a balanced combination of signals
    combined_factor = zscore_mom_resid + zscore_obv_slope + zscore_spread
    
    return RANK(combined_factor)