from __future__ import annotations
import pandas as pd
from helper import RSQUARE_T, CORR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data components
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-residualization: Strip market-exposure from returns
    # Using 30-day window to calculate trailing beta consistently
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta * mkt_ret

    # 2. Trend Quality: RSQR over a 22-day window (shorter than 30-day base case)
    # Captures the consistency of the idiosyncratic price movement
    trend_consistency = RSQUARE_T(res_ret, 22)

    # 3. Volume-Price Interaction: Confirming trends with traded volume
    # Higher volume during trend moves suggests stronger information diffusion
    vol_price_corr = CORR(res_ret, v, 22)

    # 4. Multi-factor Alpha: Combined trend quality and volume confirmation
    # Multiplication provides non-linear interaction between signal components
    raw_alpha = trend_consistency * vol_price_corr

    # 5. Cross-sectional Normalization: Mitigate impact of outliers
    # ZSCORE ensures the factor is stable across the cross-section
    return ZSCORE(raw_alpha)