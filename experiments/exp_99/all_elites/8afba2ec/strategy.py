from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Residual Momentum Factor (from Parent 1) ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market over 210 days
    # This window length is a slight adjustment from 250 to potentially capture market dynamics more responsively.
    beta = REGBETA(ret, mkt, 210)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over a year minus last month (12-1)
    # This captures the longer-term trend while avoiding short-term reversals
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 21)

    # --- Illiquidity Factor (Modified from Parent 2) ---
    adj_close = panel["adj_close"].unstack("secid") # adjusted close prices
    volume = panel["volume"].unstack("secid") # shares traded
    turnover = panel["turnover"].unstack("secid") # volume / shares outstanding

    # Calculate daily price change (absolute return)
    abs_ret = adj_close.pct_change().abs()

    # Calculate an illiquidity measure: absolute return per unit of volume, normalized by average turnover
    # This aims to capture the price impact of trading, where higher values indicate lower liquidity.
    # Using `.where(volume > 0)` to prevent division by zero for no-trade days.
    # Normalizing by average turnover helps to scale illiquidity across different stocks.
    illiq = abs_ret.div(volume.where(volume > 0)).div(TS_MEAN(turnover, 252))

    # Smooth the illiquidity measure over a 42-day window (approx 2 months)
    # A 42-day window is chosen to be more responsive than the previous 63-day window for illiquidity trends.
    smoothed_illiq = TS_MEAN(illiq, 42)

    # --- Factor Combination ---
    # Normalize both factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_illiq = ZSCORE(smoothed_illiq)

    # Combine the two normalized factors additively. This creates a diversified signal.
    # The idea is that combining two distinct drivers of alpha (residual momentum and illiquidity) 
    # could lead to a more robust and higher-performing overall factor.
    combined_factor = normalized_mom_resid + normalized_illiq

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)