from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_MEAN, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Residual Momentum Calculation (from Seed #4) ---
    # Unstack daily total returns for each security
    ret = panel["ret"].unstack("secid")
    # Get daily IMOEX return, common across all securities for a given day
    mkt = panel["mkt_ret"].groupby(level="begin").first()
    # Calculate rolling annual beta of each security to the market
    # Using TS_MEAN(ret, 250) instead of raw 250 for consistency, though REGBETA takes int as window.
    # This is a placeholder for potential future adaptive windowing if REGBETA was more flexible.
    beta = REGBETA(ret, mkt, 250) # Originally 250, kept as 250 for now.
    # Calculate residual returns: security return minus market-attributed return based on lagged beta
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over last year minus last month (12-1 pattern)
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 21)

    # --- Moving Average Gap Calculation (from Seed #22) ---
    # Unstack adjusted close prices
    px = panel["adj_close"].unstack("secid")
    # Calculate the deviation of price from its 50-day moving average
    # This represents the moving average crossover signal
    gap_ma = px / TS_MEAN(px, 50) - 1.0

    # --- Combined Factor ---
    # Combine the residual momentum and moving average gap signals
    # A multiplicative combination allows both signals to contribute positively or negatively
    # The idea is that securities with both strong residual momentum and positive MA gap are preferred.
    # This directly addresses the 'alpha_combination_search' insight by combining two weak mechanisms.
    combined_factor = mom_resid * gap_ma

    # Rank the combined factor cross-sectionally to generate the final alpha signal
    # Higher values of the combined factor indicate a stronger signal for long positions
    return RANK(combined_factor)