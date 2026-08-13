from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to build cross-sectional views
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Capture microstructure friction via price-VWAP relative divergence
    # Divergence from VWAP serves as a proxy for liquidity-driven mean reversion
    vwap_pressure = (close - vwap) / (vwap + 1e-12)
    
    # 2. Smooth signal using extended DECAYLINEAR (200 bars) to stabilize the signal
    # This forces persistence and significantly lowers turnover relative to the 60d window
    smoothed_signal = DECAYLINEAR(vwap_pressure, 200)
    
    # 3. Beta-neutralize using a 60-day rolling beta for regime adaptation
    # Shorter-term beta estimation is more reactive to current volatility regimes
    beta = REGBETA(ret, mkt_ret, 60)
    neutralized = smoothed_signal - (beta * mkt_ret.shift(1))
    
    # 4. Rank-normalized liquidity dampener
    # Rank ensures cross-sectional uniformity compared to raw turnover scaling
    # This prevents liquidity from blowing up the signal variance in high-turnover names
    dampener = RANK(turnover.ewm(span=20, adjust=False).mean())
    final_factor = neutralized * dampener
    
    # Final output returns the ranked signal across all liquid names
    return RANK(final_factor)