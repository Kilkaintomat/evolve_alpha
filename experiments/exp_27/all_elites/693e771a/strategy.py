from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_CORR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract daily returns and ruble turnover to calculate Amihud illiquidity proxy
    # We use volume / value to infer liquidity; high return-to-turnover ratio suggests illiquidity
    rets = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate raw illiquidity as absolute return divided by turnover
    # Use 60-bar TS_MEAN to smooth the signal, reducing the high turnover penalty observed in parents
    illiquidity = TS_MEAN(rets.abs() / (val + 1e-9), 60)
    
    # Get Brent trend context to modulate the factor
    # This acts as a regime-filter to improve beta-neutral book performance
    brent = panel['brent'].unstack('secid')
    brent_trend = brent.diff(20)
    
    # Combine the liquidity anomaly with the macro trend context
    # We use correlation to scale the liquidity anomaly by its alignment with the Brent price change
    # This provides a macro-conditioned tilt to the cross-sectional ranking
    macro_mod = TS_CORR(illiquidity, brent_trend, 60)
    
    # The final factor uses the liquidity signal weighted by macro alignment
    # RANK ensures the result is cross-sectionally consistent for the book simulator
    factor = RANK(illiquidity * macro_mod)
    
    return factor