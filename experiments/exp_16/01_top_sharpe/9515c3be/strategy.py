from __future__ import annotations
import pandas as pd
from helper import REGBETA, RANK, EMA, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Beta-residualize returns to isolate company-specific alpha
    # Using 90-day window to align with slow-momentum survivor profiles
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    mom_factor = RANK(resid_ret.rolling(90).mean())
    
    # 2. VWAP Pressure: Close vs VWAP represents execution-related liquidity anomalies
    # Captured as (price/vwap - 1) to identify mean-reversion or momentum in execution
    vwap_factor = RANK(close / (vwap + 1e-12) - 1.0)
    
    # 3. Liquidity/Turnover filtering: Relative turnover surge
    # Identifies active interest in the name, normalizing across the cross-section
    liq_factor = RANK(turnover / turnover.rolling(90).mean())
    
    # Ensemble: Combine components with weights favoring idiosyncratic return
    raw_signal = (0.5 * mom_factor) + (0.3 * vwap_factor) + (0.2 * liq_factor)
    
    # 4. Smoothing: Apply DECAYLINEAR to enforce persistent, slow-moving ranking
    # This aligns the tempo with the <10x annual turnover target
    smoothed_signal = DECAYLINEAR(raw_signal, 126)
    
    # Final cross-sectional normalization for stable book construction
    return RANK(smoothed_signal)