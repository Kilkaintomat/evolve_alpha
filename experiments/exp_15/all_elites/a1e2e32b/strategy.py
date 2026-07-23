from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure pressure: Close vs VWAP
    # Measures intraday price execution efficiency; normalized to avoid extreme divergence
    raw_divergence = (c - vw) / (vw + 1e-12)
    
    # 2. Add Relative Volume weighting for conviction bias
    # Rel_vol emphasizes moves backed by higher-than-average volume, filtering noise
    avg_vol = TS_MEAN(vol, 20)
    rel_vol = vol / (avg_vol + 1e-12)
    conviction_signal = raw_divergence * rel_vol
    
    # 3. Reactive macro-trend conditioning
    # Using 20/5 windows to improve sensitivity to immediate macro regime flips
    macro_trend = usdrub.rolling(20).mean().diff(5).apply(lambda x: (x > 0).astype(float) * 2 - 1)

    # 4. Aggressive smoothing for turnover reduction
    # 252-day DECAYLINEAR forces long-term signal persistence as required for low churn
    smoothed_signal = DECAYLINEAR(conviction_signal, 252) * macro_trend

    # 5. Final cross-sectional rank normalization
    # Ensures stable distribution across names, crucial for the long-short harness
    return RANK(smoothed_signal)