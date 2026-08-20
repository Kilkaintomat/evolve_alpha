from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to cross-sectional wide format for efficient processing
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].groupby(level='begin').first()
    
    # 1. Microstructure Alpha: VWAP to Close divergence as a proxy for liquidity pressure
    # Institutional flow often manifests as a persistent gap between price and volume-weighted averages
    pressure = (vw / c) - 1.0
    
    # 2. Residualization: Neutralize market beta exposure to isolate stock-specific alpha
    # Beta estimated on 250 bars to provide a stable risk-neutral signal component
    beta = REGBETA(ret, mkt, 250)
    residual_pressure = pressure - (beta.shift(1) * mkt)
    
    # 3. Macro Conditioning: Capture FX sensitivity to align with structural market shifts
    # Using a 30-bar rolling window for FX trend, more responsive than 60 bars
    fx_trend = usdrub.pct_change(30).reindex(residual_pressure.index, method='ffill')
    
    # Interaction: Amplify pressure signals that align with macro-regime trends
    # This filters out noise-driven pressure that lacks structural support
    raw_alpha = residual_pressure.mul(fx_trend, axis=0)
    
    # 4. Smoothing: Apply 20-bar EMA to stabilize the signal and reduce turnover
    # This directly addresses high signal turnover (910.3) observed in previous lineage
    smoothed_alpha = EMA(raw_alpha, 20)
    
    # 5. Normalization: ZSCORE ensures stable, continuous ranking across the cross-section
    # Avoids binary thresholding to preserve information in the tails
    return ZSCORE(smoothed_alpha)