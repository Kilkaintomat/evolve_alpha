from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data components
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure signal: normalized price-VWAP divergence captures liquidity-driven pressure
    # Using ZSCORE ensures the signal is stable cross-sectionally before aggregation
    pressure = (c - vwap) / (c + 1e-9)
    raw_micro = ZSCORE(pressure)

    # 2. Market-neutralization: filter out systemic beta exposure from the momentum component
    # REGBETA allows us to capture the idiosyncratic return residue relative to IMOEX
    idiosyncratic_ret = RET_RESIDUAL = ret - REGBETA(ret, mkt_ret, 250) * mkt_ret.shift(1)
    
    # 3. Combine signals: synthesize microstructure pressure with residualized return momentum
    # The interaction between short-term mean reversion (inverse pressure) and medium-term trend (residualized return) 
    # provides a balanced alpha signal
    combined_alpha = -raw_micro + ZSCORE(idiosyncratic_ret.rolling(20).mean())

    # 4. Decay: apply linear decay to smooth signal transitions and reduce signal turnover 
    # This addresses the issue of high execution costs identified in the lineage
    smoothed_alpha = DECAYLINEAR(combined_alpha, 20)

    # 5. Final ranking for cross-sectional consistency
    return RANK(smoothed_alpha)