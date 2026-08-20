from __future__ import annotations
import pandas as pd
from helper import ZSCORE, TS_MEAN, TS_CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and macro context; adjust_close is preferred for return consistency
    c = panel['adj_close'].unstack('secid')
    usdrub = panel['usdrub'].groupby(level='begin').first()
    
    # Calculate 60-bar rolling return for stocks and USDRUB trend (approx 3 months)
    # This captures a more persistent structural trend than 48-bar cumulative noise
    ret_stock = c.pct_change(60)
    usdrub_trend = usdrub.pct_change(60)
    
    # Align macro trend with the cross-section
    usdrub_trend = usdrub_trend.reindex(ret_stock.index)
    
    # Mechanism: Alpha is defined as the correlation between stock returns and 
    # the macro trend, ranked cross-sectionally to identify stocks that respond
    # structurally to FX fluctuations.
    # Using rolling correlation over 60 bars stabilizes the information horizon.
    factor = TS_CORR(ret_stock, usdrub_trend, 60)
    
    # ZSCORE transforms the signal into a cross-sectional ranking,
    # ensuring that we pick the top names while accounting for volatility
    # and avoiding binary thresholding issues.
    return ZSCORE(factor)