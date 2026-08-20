from __future__ import annotations
import pandas as pd
from helper import RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. VWAP Pressure: Close vs VWAP divergence (60-day EMA to lower turnover)
    # Divergence from daily VWAP often indicates temporary liquidity imbalances.
    vwap_divergence = EMA(close / vwap - 1, 60)

    # 2. Volume Intensity: Normalize volume by 60-day average
    # High volume confirms the pressure signal, increasing signal conviction.
    vol_norm = volume / EMA(volume, 60)

    # 3. Microstructure Range Adjustment: (High - Low) / Close
    # Normalizing by range volatility avoids over-leveraging high-beta junk stocks.
    range_vol = (high - low) / close
    vol_adj = EMA(range_vol, 60)

    # 4. Construct Composite Factor
    # Combine divergence and volume intensity, inverse-scaled by range volatility.
    # Using rank ensures cross-sectional stability and adherence to the neutral book requirement.
    combined_signal = (vwap_divergence * vol_norm) / (vol_adj + 1e-9)

    # Final ranking for beta-neutral projection
    return RANK(combined_signal)