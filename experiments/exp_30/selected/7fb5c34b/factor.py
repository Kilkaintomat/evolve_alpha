from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for trend and gap analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate overnight gap and intraday trend
    # Overnight gap captures early session information diffusion
    gap = (open_p / close.shift(1)) - 1
    # Calculate beta-residual return to focus on stock-specific momentum
    # We use a 250-bar window as it provides a stable estimate of the beta
    beta = REGBETA(panel['ret'].unstack('secid'), mkt, 250)
    resid_ret = panel['ret'].unstack('secid') - (beta.shift(1) * mkt)
    
    # Compute a smoothed idiosyncratic momentum signal
    # EMA with span 20 balances responsiveness with turnover reduction
    signal = EMA(resid_ret.rolling(20).mean(), 20) - gap
    
    # ZSCORE ensures the factor is cross-sectionally ranked, vital for the long-only harness
    return ZSCORE(signal)