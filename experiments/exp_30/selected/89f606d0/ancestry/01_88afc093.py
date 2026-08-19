from __future__ import annotations
import pandas as pd
from helper import ZSCORE, TS_MEAN, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volumes for liquidity metrics
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # USDRUB trend for macro-conditioning (structural alpha)
    usdrub = panel['usdrub'].groupby(level='begin').first()
    fx_trend = usdrub.rolling(60).mean().pct_change(20)
    
    # Amihud Illiquidity: |ret| / volume_rubles, smoothed over 60 bars
    # Captures structural liquidity frictions rather than price noise
    ret = panel['ret'].unstack('secid')
    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
    
    # Interaction: Liquidity friction * FX macro trend
    # We flip the sign for ranking to identify under-priced liquidity premiums
    factor = -1.0 * amihud.mul(fx_trend, axis=0)
    
    # Normalize via ZSCORE to provide a continuous, cross-sectional ranking
    # Avoids the binary thresholding which leads to high turnover/poor tail separation
    return ZSCORE(factor)