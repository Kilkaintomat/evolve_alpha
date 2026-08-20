from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, TS_CORR, TS_SUM, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data streams
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Extended windows (60, 40) improve noise filtering (Insight: parameter_tuning)
    adv60 = TS_MEAN(val, 60)
    
    # Microstructure: Relative volume pressure (Insight: strategy_mutation)
    # Normalizing volume against a 60-day mean reduces local noise
    rel_vol = vol / (adv60 + 1e-6)
    
    # Macro-tilt: USDRUB trend interaction (Insight: mechanism_expansion)
    # Captures regime-specific performance tied to currency volatility
    fx_trend = (usdrub / usdrub.shift(60) - 1)
    
    # Signal construction: Replace exponentiation with additive blend (Insight: strategy_mutation)
    # This stabilizes turnover which was previously ballooned by exponentiation
    corr_vwap_vol = TS_CORR(RANK(vwap), RANK(rel_vol), 60)
    raw_signal = (corr_vwap_vol * fx_trend)
    
    # Smoothing: EMA-60 reduces churn and improves information horizon
    # This addresses the 1.0 bar decay bottleneck
    smoothed = EMA(raw_signal, 60)
    
    # Final cross-sectional output normalized to ZSCORE to maintain stable book sizing
    return ZSCORE(smoothed)