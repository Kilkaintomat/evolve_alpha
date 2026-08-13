from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and context inputs for liquidity and macro analysis
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Calculate Amihud liquidity shock: absolute return normalized by turnover value
    # This captures the price impact per unit of trading volume (higher = more illiquid)
    amihud = ret.abs() / (val + 1e-9)

    # 2. Beta-residualize the liquidity metric
    # Estimate beta of liquidity to market returns using 250-day window and remove market-wide liquidity shocks
    # This focuses the alpha on idiosyncratic liquidity frictions
    beta_liq = REGBETA(amihud, mkt_ret, 250)
    resid_liq = amihud - beta_liq.shift(1) * mkt_ret

    # 3. Macro regime conditioning: RUONIA trend
    # Condition the liquidity alpha by the rolling 60-day direction of interest rates
    # This allows the factor to capture regime-specific risk premia
    ruonia_trend = ruonia.pct_change(60)
    conditioned_alpha = resid_liq * ruonia_trend

    # 4. Smooth the alpha with a longer decay window to improve signal persistence
    # DECAYLINEAR(60) reduces high-frequency rank flipping and lowers annual turnover
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 60)

    # 5. Return cross-sectional rank for stable long-short book construction
    # RANK ensures the factor is distributionally neutral and robust for portfolio projection
    return RANK(smoothed_alpha)