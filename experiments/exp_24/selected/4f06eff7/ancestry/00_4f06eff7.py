from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract structural components for microstructure analysis
    c = panel['adj_close'].unstack('secid')
    v_raw = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['value'].unstack('secid')
    
    # 1. Microstructure pressure: Close-to-VWAP divergence captures short-term price pressure
    # Divergence from VWAP is an informative proxy for institutional flow imbalances
    divergence = (c - v_raw) / v_raw
    
    # 2. Beta-residualization: Strip market beta from individual stock price moves
    # This ensures the signal focuses on stock-specific alpha rather than index exposure
    beta = REGBETA(panel['ret'].unstack('secid'), mkt, 250).shift(1)
    residual_div = divergence - (beta * mkt)
    
    # 3. Liquidity weighting: Scale signal strength by turnover conviction
    # High-volume moves represent more significant institutional consensus
    vol_norm = vol / TS_MEAN(vol, 20)
    weighted_div = residual_div * vol_norm
    
    # 4. Temporal smoothing: Apply decay weighting to suppress noise and improve stability
    # A 20-bar decay window balances information horizon and turnover costs
    smoothed_div = DECAYLINEAR(weighted_div, 20)
    
    # 5. Cross-sectional normalization: Robust ranking via ZSCORE
    # ZSCORE improves comparability across the diverse cross-section and reduces outliers
    factor = ZSCORE(smoothed_div)
    
    # Return the ranked cross-sectional distribution
    return RANK(factor)