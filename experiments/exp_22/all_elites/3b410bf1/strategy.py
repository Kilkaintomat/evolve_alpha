from __future__ import annotations
import pandas as pd
from helper import RANK, TS_RANK, DECAYLINEAR, TS_CORR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract price and macro data
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # Neutralize returns against market beta to get idiosyncratic residuals
    # This ensures the factor captures stock-specific skill rather than market-wide moves
    beta = REGBETA(ret, mkt_ret, 252)
    residuals = ret - beta.shift(1) * mkt_ret
    
    # Calculate macro sensitivity to Brent crude oil
    # This captures the energy-sector dependency of the MOEX constituents
    macro_sensitivity = TS_CORR(residuals, brent, 60)
    
    # Calculate raw ratio of low relative to close as a proxy for buying support
    # This captures intraday relative strength within the local price band
    ratio = panel['low'].unstack('secid') / (panel['close'].unstack('secid') + 1e-12)
    
    # Combine price support proxy with macro sensitivity
    # The rank transform ensures cross-sectional ordering is consistent
    combined_signal = RANK(TS_RANK(ratio, 60)) * RANK(macro_sensitivity)
    
    # Apply DECAYLINEAR smoothing with a 60-bar window to reduce turnover
    # This forces persistence in the signal, mitigating the high trading costs observed in the parent
    smoothed_factor = DECAYLINEAR(combined_signal, 60)
    
    # Return the finalized cross-sectional rank for position sizing
    return RANK(smoothed_factor)