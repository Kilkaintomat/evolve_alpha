from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market data
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Path consistency: Measure how linear the residual return path is
    # Residualizing returns against 30-day market beta for idiosyncratic strength
    beta = REGBETA(ret, mkt_ret, 30)
    resid_ret = ret - beta.shift(1) * mkt_ret
    # Use RSQUARE_T to capture persistent trend quality (path quality)
    trend_consistency = RSQUARE_T(resid_ret.cumsum(), 40)

    # 2. Liquidity normalization: Target idiosyncratic flow
    # Use 30-day beta to neutralize market shocks to liquidity estimation
    amihud = val / (ret.abs() + 1e-6)
    beta_liq = REGBETA(amihud, mkt_ret, 30)
    resid_liquidity = amihud - beta_liq.shift(1) * mkt_ret
    # Rank-based scoring for robust liquidity component
    liquidity_score = RANK(resid_liquidity) * RANK(tr)

    # 3. Integration: Combine trend consistency with liquidity convictions
    # Smoothing with 250-day DECAYLINEAR to enforce slow, structural persistence
    raw_signal = trend_consistency * liquidity_score
    smoothed_signal = DECAYLINEAR(raw_signal, 250)

    # Final cross-sectional ranking
    return RANK(smoothed_signal)