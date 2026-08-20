from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, REGBETA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculation
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Mechanism: Calculate price-volume interplay using 20-day rolling correlation
    # This captures how price changes correlate with liquidity shocks, a proxy for information diffusion
    pv_corr = CORR(ret, turnover, 20)

    # Residualization: Remove market beta exposure to isolate idiosyncratic information
    # Beta estimated on a 250-day window following the standard approach
    beta = REGBETA(ret, mkt, 250)
    beta_neutral_pv = pv_corr - (beta * mkt)

    # Smoothing: Apply EMA to ensure signal persistence and reduce high-frequency noise
    # This reduces signal churn (improving turnover penalty) and stabilizes the factor
    smoothed_pv = EMA(beta_neutral_pv, 20)

    # Normalization: Rank cross-sectionally to create a stable signal for the long-short book
    # Consistent ranking ensures the top/bottom tails are well-defined for the bet
    return RANK(smoothed_pv)