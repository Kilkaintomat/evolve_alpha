from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, TS_MEAN, TS_SUM, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data and handle missing values for calculation
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Estimate beta using a 250-bar rolling window to ensure market neutrality
    # This addresses the negative beta-neutral book performance observed in parent lineages
    beta = REGBETA(ret, mkt_ret, 250)
    
    # 2. Construct beta-residual return to focus on stock-specific alpha
    # This isolates the idiosyncratic component of returns from market-wide movements
    res_ret = ret - beta * mkt_ret
    
    # 3. Build a liquidity-based anomaly metric (Amihud proxy)
    # Amihud = |res_ret| / volume. High liquidity pressure often predicts mean reversion.
    # Using volume + 1 to avoid division by zero.
    amihud = abs(res_ret) / (v + 1)
    
    # 4. Smooth the liquidity signal to reduce churn (turnover reduction strategy)
    # EMA with span 60 bars (approx. 6 days) balances persistence with reactivity.
    smoothed_factor = EMA(amihud, 60)
    
    # 5. Return cross-sectional rank as the final signal.
    # Ranking ensures the factor is distribution-invariant and fits the long-only book harness.
    return RANK(smoothed_factor)