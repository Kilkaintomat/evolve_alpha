from __future__ import annotations
import pandas as pd
from helper import REGBETA, TS_SUM, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns for vector processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Calculate residual returns to ensure beta-neutrality, as original signals correlated too strongly with market beta
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta * mkt_ret

    # Overnight gap calculation normalized by recent volatility
    gap = (open_p - prev_close) / (close.rolling(20).std() + 1e-9)

    # Liquidity-conditioned signal: volume-weighted price momentum
    # Using volume to weight the residualized return ensures that high-conviction moves dominate the signal
    v_weight = volume / volume.rolling(60).median()
    signal = res_ret * v_weight + gap

    # Final ranking across the cross-section to output the alpha factor
    return RANK(signal.rolling(10).mean())