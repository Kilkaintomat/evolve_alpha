from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover_ratio = panel['turnover'].unstack('secid')

    # 1. Harmonized Trend Momentum: 120-day DECAYLINEAR for high signal persistence
    # Volume-weighting filters for conviction; DECAYLINEAR prevents churn associated with simple rolling windows
    vol_smooth = DECAYLINEAR(vol, 60)
    trend = DECAYLINEAR(ret * (vol / (vol_smooth + 1e-9)), 120)

    # 2. Harmonized Microstructure Filter: Close-to-VWAP divergence (60d decay)
    # Harmonized to 60-day window to align with momentum horizon and reduce noise divergence
    micro_reversion = DECAYLINEAR((close / (vwap + 1e-9)) - 1.0, 60)
    
    # 3. Dynamic Liquidity Context: 60-day turnover regime scaling
    # Normalizes reversion signal strength based on market depth to avoid noise-driven churn
    liq_regime = ZSCORE(turnover_ratio.rolling(60).mean())
    micro_signal = micro_reversion * (1.0 + liq_regime)

    # 4. Volatility Filtering: Parkinson range to penalize high-idiosyncratic-risk names
    # Square-gating ensures high-volatility assets are suppressed more aggressively
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 5. Signal Synthesis: Combine trend with Microstructure and Vol-gate
    # Weighted additive structure; parameters balanced for beta-neutral execution
    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(micro_signal)) * vol_gate

    # 6. Final Rank output for cross-sectional stability and beta-neutral book risk alignment
    return RANK(raw_signal)