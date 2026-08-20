from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, LOG, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Get raw inputs for microstructure analysis
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Microstructure mechanism: Daily Range (High-Low) scaled by Volume
    # Captures liquidity-driven volatility/price pressure per unit of volume
    # We add 1e-9 to avoid division by zero
    micro_range = (h - l) / (v + 1e-9)
    
    # Signal transformation: smooth the volatility component to reduce noise
    # Using EMA 10 to capture recent microstructure changes without excessive lag
    signal_raw = EMA(micro_range, 10)
    
    # Market neutralization: remove beta to ensure alpha is idiosyncratic
    # 120-day estimation window balances regime-sensitivity and robustness
    beta = REGBETA(ret, mkt_ret, 120)
    beta_neutral = signal_raw - (beta * mkt_ret.reindex(signal_raw.index, method='ffill'))
    
    # Liquidity neutralisation: remove log-volume effect to avoid volume-bias
    # This forces the factor to focus on relative price-discovery efficiency
    log_v = LOG(v + 1.0)
    liquidity_neutral = beta_neutral - (REGBETA(beta_neutral, log_v, 60) * log_v)
    
    # Final cross-sectional ranking to standardize and identify relative performers
    # Standardized score allows for consistent book size allocation
    return ZSCORE(liquidity_neutral)