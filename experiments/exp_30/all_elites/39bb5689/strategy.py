from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary fields into wide panel format
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Use decay-weighted beta estimation (trailing 60) for regime-adaptive sensitivity
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Amihud-style illiquidity measure: abs(ret) / ruble turnover
    # This captures liquidity premium and price-pressure anomalies
    amihud = ret.abs() / (val + 1e-6)
    
    # Microstructure pressure: rank the divergence between close and vwap
    # Augmented by Amihud to filter out signals where liquidity is too thin
    vwap_divergence = (close - vwap) / (close + 1e-9)
    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence) - RANK(amihud)
    
    # Apply DECAYLINEAR(120) to significantly smooth the ranking and curb turnover
    # High smoothing is required to mitigate the 0.0025 turnover regularizer penalty
    smoothed_signal = DECAYLINEAR(alpha_raw, 120)
    
    # Final cross-sectional normalization for stable long-only book construction
    return ZSCORE(smoothed_signal)