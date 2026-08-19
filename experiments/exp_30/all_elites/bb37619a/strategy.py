from __future__ import annotations
import pandas as pd
from helper import REGBETA, ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary fields for idiosyncratic and microstructure analysis
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate beta-residual return to isolate idiosyncratic alpha
    # Using a 250-bar window for stable beta estimation as a baseline
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Volume-price divergence: (price - vwap) / vwap
    # High relative price to vwap indicates potential over-extension or liquidity pressure
    price_vwap_div = (close - vwap) / (vwap + 1e-9)
    
    # Combine idiosyncratic return with microstructure pressure
    # We look for idiosyncratic reversals (negative correlation with recent resi_ret)
    # and mean reversion against vwap divergence
    raw_alpha = - (resi_ret + 0.5 * price_vwap_div)
    
    # Apply DECAYLINEAR to smooth the signal and reduce churn
    # This mitigates high turnover costs identified in the lineage stats
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # Use ZSCORE for cross-sectional ranking consistency across the liquid universe
    return ZSCORE(smoothed_alpha)