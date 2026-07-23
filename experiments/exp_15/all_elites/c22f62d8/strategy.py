from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for trend estimation
    close = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate daily total returns (1-day log return approx)
    ret = close.pct_change()
    
    # Estimate rolling beta over 120 bars to capture regime-specific sensitivity
    beta = REGBETA(ret, mkt_ret, 120)
    # Calculate idiosyncratic (residual) return to focus on stock-specific alpha
    residual_ret = ret - beta.shift(1) * mkt_ret
    
    # Compute relative volume surge to filter trends by liquidity conviction
    # High volume relative to the 120-bar mean confirms trend significance
    rel_vol = volume / TS_MEAN(volume, 120)
    
    # Combine the residual return with the liquidity-surge conviction
    raw_signal = residual_ret * rel_vol
    
    # Use a long-window DECAYLINEAR to ensure signal persistence and low turnover
    # This aligns the factor with the fitness requirement for consistent, slow-moving ranks
    factor = DECAYLINEAR(raw_signal, 120)
    
    return factor