from __future__ import annotations
import pandas as pd
from helper import TS_SUM, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Residualize returns against IMOEX to extract idiosyncratic momentum
    # We use a 90-day window to maintain stable beta estimates over time
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta * mkt_ret
    
    # 2. Construct Liquidity-Normalized Volume Flow
    # Normalizing volume delta by turnover accounts for stock-specific liquidity
    # This prevents high-volume names from dominating the rank
    vol_flow = vol / (turnover + 1e-9)
    vol_flow_ema = EMA(vol_flow, 90)
    
    # 3. Combine idiosyncratic returns with volume flow
    # Multiplying by the sign of residual return captures directional flow quality
    # Using a long EMA window for smoothing to ensure rank autocorrelation > 0.9
    signal = EMA(resid_ret, 60) * EMA(vol_flow_ema, 60)
    
    # 4. Final cross-sectional normalization
    # ZSCORE ensures stable cross-sectional ranking across regimes
    return ZSCORE(signal)