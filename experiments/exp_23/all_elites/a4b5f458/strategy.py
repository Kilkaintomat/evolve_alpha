from __future__ import annotations
import pandas as pd
from helper import RANK, TS_SUM, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Raw pricing components
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    # Daily returns calculated from adjusted close to avoid bias
    r = c.pct_change(fill_method=None)
    
    # Institutional flow pressure proxy: combine open-sum and return-sum with turnover weight
    # Higher volume during trends confirms institutional participation
    momentum_signal = (TS_SUM(o, 10) * TS_SUM(r, 10)) * EMA(v, 20)
    
    # Smooth the momentum signal using EMA to reduce turnover and daily noise
    smoothed_signal = EMA(momentum_signal, 20)
    
    # Macro-regime filter: adjust signal core based on the direction of currency trends
    # USDRUB momentum acts as a proxy for localized macro risks in Russian markets
    macro_regime = (fx.pct_change(20) > 0).astype(int) * 2 - 1
    
    # Final ranking with macro conditioning
    return macro_regime * RANK(smoothed_signal)