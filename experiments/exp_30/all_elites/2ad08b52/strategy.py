from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations: Close, VWAP, High, Low
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure signal: VWAP divergence
    # Institutional execution pressure is often reflected in the gap between close and vwap
    # We bet against the divergence to capture mean-reversion
    vwap_divergence = - (c / (v + 1e-9) - 1.0)

    # 2. Path quality: Parkinson range volatility
    # Normalize the signal by daily volatility (High/Low) to avoid scaling issues in high-vol regimes
    parkinson_vol = (h / (l + 1e-9)).rolling(20).mean()
    
    # 3. Combine microstructure anomaly with volatility normalization
    # Scaling prevents noisy, high-vol names from dominating the signal
    raw_alpha = vwap_divergence / (parkinson_vol + 1e-6)

    # 4. Temporal smoothing (DECAYLINEAR 90)
    # Increase signal horizon to reduce turnover and avoid the 1000+ turnover penalty seen in lineage
    smoothed_alpha = DECAYLINEAR(raw_alpha, 90)

    # 5. Final cross-sectional normalization
    # Rank stocks based on their relative attractiveness across the universe
    return ZSCORE(smoothed_alpha)