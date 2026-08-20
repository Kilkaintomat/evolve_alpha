from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, EMA, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate liquidity proxy: relative turnover vs baseline
    # Using turnover ratio helps isolate liquidity anomalies
    turnover_ratio = panel['turnover'].unstack('secid')
    
    # Momentum base: 20-day EMA
    mom = EMA(ret, 20)
    
    # Z-score normalization for liquidity sensitivity
    # This dampens the impact of extreme illiquid names
    liq_adj = ZSCORE(turnover_ratio.rolling(20).mean())
    
    # Interaction: Momentum adjusted by liquidity and lagged market return to capture lead-lag
    # Lead-lag component: interaction with t-1 market return
    lead_lag = mom * mkt_ret.shift(1)
    
    # Combine into raw alpha signal
    raw_alpha = lead_lag / (liq_adj.abs() + 1e-9)
    
    # Apply DECAYLINEAR to smooth the factor trajectory
    # 20-day decay is chosen to balance persistence and response speed
    return DECAYLINEAR(raw_alpha, 20)