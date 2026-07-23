from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for cross-sectional operations
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Beta-Residualization: focus on idiosyncratic return trend
    # Estimate rolling beta over 90 bars to capture stable link to IMOEX
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity Filter: use Amihud (value/ret_abs) to down-weight noise
    # Use 60-bar lookback for liquidity stability
    amihud = (value / (ret.abs() + 1e-9)).rolling(60).mean()
    liq_score = TS_RANK(amihud, 60)

    # 3. Volume-Weighted Trend: reinforce residual returns with relative flow
    # Relative volume helps confirm price moves
    rel_vol = vol / vol.rolling(60).mean()
    trend_signal = resid_ret * rel_vol

    # 4. Multi-stage Smoothing: use 120-bar DECAYLINEAR for persistence
    # This enforces the 'slow and smooth' requirement, reducing annual turnover
    raw_factor = trend_signal * liq_score
    factor = DECAYLINEAR(raw_factor, 120)

    # Return the wide cross-sectional factor matrix
    return factor