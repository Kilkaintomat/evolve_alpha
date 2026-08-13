from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: Unstacking to wide format for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    # Use turnover for volume-based scaling
    tv = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Conditioned by Parkinson range (H-L) to account for volatility risk
    price_range = (h - l) + 1e-9
    price_pressure = (c - vwap) / (price_range + 1e-9)
    # Apply non-linear power to accentuate extreme liquidity events
    intraday_pressure = SIGNEDPOWER(ZSCORE(price_pressure), 1.2)

    # 2. Liquidity flow: Incorporate turnover to capture institutional participation
    # This filters for events where price-vwap divergence is supported by high trading volume
    flow_signal = intraday_pressure * tv

    # 3. Dual-decay mechanism to optimize turnover and persistence
    # Fast signal catches short-term mean reversion, slow signal maintains structural alignment
    fast_signal = DECAYLINEAR(flow_signal, 20)
    slow_signal = DECAYLINEAR(flow_signal, 120)
    combined_signal = 0.4 * fast_signal + 0.6 * slow_signal

    # 4. Final cross-sectional ranking
    # RANKing provides a robust ordinal basis for long-only selection, ignoring absolute price scale
    return RANK(combined_signal)