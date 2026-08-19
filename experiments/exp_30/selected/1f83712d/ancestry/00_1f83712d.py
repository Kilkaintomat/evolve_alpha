from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')

    # Calculate beta-residual returns to isolate idiosyncratic trend
    # Beta estimated on 250 bars to capture stable market sensitivities
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Momentum: 15-bar EMA of beta-residual returns
    # EMA provides a smoother alternative to raw returns, reducing signal noise
    momentum = EMA(res_ret, 15)

    # Amihud-style illiquidity proxy: absolute return divided by dollar volume
    # High illiquidity names are penalized to prevent trading in high-cost environments
    amihud = abs(res_ret) / (value + 1e-9)
    
    # Combine momentum with an illiquidity penalty
    # Scaling factor reduces turnover by favoring more liquid, reliable trends
    raw_signal = momentum / (1.0 + 100 * amihud.rolling(20).mean())

    # Cross-sectional ZSCORE to normalize for book construction
    return ZSCORE(raw_signal)