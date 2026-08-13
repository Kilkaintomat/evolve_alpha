from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, SLOPE_T, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend: Beta-residual style momentum
    # Use 30-day slope of adj price as the trend component
    price_trend = SLOPE_T(c, 30)

    # 2. Microstructure: Price-to-VWAP divergence
    # Replaced high-turnover overnight gap with smoothed divergence to capture mean reversion
    divergence = (c - vwap) / (c + 1e-9)
    micro_signal = TS_MEAN(divergence, 5)

    # 3. Conviction: Abnormal volume using CS rank to identify institutional flows
    # Rank volume to identify relative liquidity shocks
    abnormal_v = RANK(v / EMA(v, 60))

    # 4. Macro-Interaction: Trend conditioning to reduce style crowding
    # Scale momentum by the recent trend of USDRUB to adapt to currency regimes
    macro_trend = SLOPE_T(usdrub, 20)
    combined_trend = price_trend * RANK(macro_trend)

    # 5. Volatility Normalization: Stable EMA-based range dampener
    # Replaced reactive 20-day mean with 60-day EMA for better structural regime capture
    range_vol = EMA(h / l, 60)
    vol_dampener = ZSCORE(range_vol)

    # 6. Composite Alpha
    # Combine trend, macro, and conviction; add microstructure divergence
    raw_signal = (combined_trend * abnormal_v) + micro_signal
    final_signal = raw_signal / (1.0 + vol_dampener)

    # 7. Final Ranking
    # Cross-sectional ordering pays in a long-only book
    return RANK(final_signal)