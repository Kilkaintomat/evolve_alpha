from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for vectorised operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    imoex = panel['imoex'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
    # Keeping 120-day beta window to maintain regime-sensitive systematic removal
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Liquidity Risk: Amihud liquidity proxy for price impact capture
    # Log-transformed to reduce sensitivity to extreme low-volume outliers
    amihud = np.log(resid_ret.abs() / (value + 1e-6) + 1.0).rolling(60).median()
    
    # 3. Risk-Dampening: Parkinson volatility penalty
    # Penalises names with widening high/low ranges, indicating instability
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson_vol)
    
    # 4. Regime Gate: IMOEX momentum-based filter to gate exposure
    # Ensures the strategy scales back during periods of overall market trend reversal
    imoex_trend = (imoex / imoex.shift(20)) - 1
    regime_gate = 1.0 - RANK(imoex_trend.abs().rolling(60).mean())
    
    # 5. Integrate Mechanism: Non-linear alpha construction
    # Combine idiosyncratic residual momentum with liquidity log-scaling and regime-gating
    raw_signal = resid_ret * amihud * vol_dampener * regime_gate
    
    # 6. Smoothing: 40-day EMA for improved recency response while controlling turnover
    # Reduced span from 80 to 40 as per strategy_mutation insights
    smoothed_signal = EMA(raw_signal, span=40)
    
    # Final cross-sectional rank scaling for stationarity
    return RANK(smoothed_signal)