from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and returns for signal construction
    c = panel['close'].unstack('secid')
    adj = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate beta-residual returns to isolate idiosyncratic signals
    beta = REGBETA(ret, mkt, 250)
    res_ret = ret - beta.shift(1) * mkt
    
    # Create a volume-weighted price deviation metric
    # This captures the interaction between recent price trend and trading intensity
    # We use a 60-bar window to capture persistent microstructure effects
    vw_price = TS_MEAN(adj * vol, 60) / TS_MEAN(vol, 60)
    price_dev = (adj - vw_price) / adj
    
    # Combine the residual return signal with price deviation
    # The signal is smoothed via Rank to ensure cross-sectional monotonicity
    signal = RANK(res_ret.rolling(5).mean()) * RANK(price_dev)
    
    # Return the ranking for the cross-sectional harness
    return RANK(signal)