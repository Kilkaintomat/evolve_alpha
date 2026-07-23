from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format (begin x secid)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    # Use turnover (volume/shares) to normalize for company scale
    turnover = panel['turnover'].unstack('secid')
    
    # Use 42-day beta for dynamic market sensitivity estimation
    beta = REGBETA(ret, mkt_ret, 42)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Liquidity intensity: current turnover relative to its long-term average
    # This captures abnormal activity which often precedes persistent moves
    t_ema = EMA(turnover, 63)
    liq_surge = turnover / (t_ema + 1e-12)
    
    # Signal construction: idiosyncratic return weighted by liquidity surge
    # Normalize by trailing volatility to dampen high-noise assets
    raw_signal = (resid_ret * liq_surge) / (TS_STD(resid_ret, 63) + 1e-12)
    
    # Final smooth: 63-bar EMA to maintain low turnover and rank stability
    # consistent with the slow-smooth tempo requirement
    return EMA(raw_signal, 63)