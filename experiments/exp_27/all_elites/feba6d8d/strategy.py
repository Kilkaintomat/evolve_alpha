from __future__ import annotations
import pandas as pd
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and ensure they are wide frames
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Price-to-VWAP divergence (mean reversion)
    # Window increased to 60 to target persistent institutional imbalances
    divergence = EMA((c / (v + 1e-12)) - 1.0, 60)

    # 2. Macro-conditioned Trend: Volume-weighted price trend
    # Capture directional price movement weighted by volume
    price_diff = c.diff(5)
    vol_weight = vol / vol.rolling(20).mean()
    trend = EMA(price_diff * vol_weight, 60)

    # 3. Macro conditioning: Sign trend by USDRUB direction
    # If FX is trending up, favor trend following in assets
    fx_trend = fx.diff(10).apply(lambda x: (x > 0).astype(int) * 2 - 1)
    macro_factor = trend * fx_trend

    # Combine the reversion mechanism with the macro-trend mechanism
    # Weighting is balanced to neutralize idiosyncratic noise
    return -1.0 * divergence + 0.5 * macro_factor