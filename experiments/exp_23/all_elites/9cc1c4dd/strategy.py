from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, ZSCORE, RANK
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    sec = panel['sector'].unstack('secid')
    
    # 1. Volume-price divergence: VWAP relative to Close represents
    # intraday microstructure pressure. Neutralized by sector to avoid style clusters.
    div = INDNEUTRALIZE(vw / c - 1.0, sec)
    
    # 2. Volatility scaling: Normalize the divergence signal by 20-day rolling
    # volatility to avoid over-weighting volatile, low-conviction assets.
    # Using ZSCORE on volatility-adjusted signal as a robust cross-sectional filter.
    vol_adj = div / (TS_STD(c, 20) + 1e-9)
    signal = ZSCORE(vol_adj)
    
    # 3. Macro regime conditioning: Use short-term USDRUB returns to
    # tilt the ranking, capturing currency-linked cross-sectional patterns.
    # The trend is captured as a 5-day return on the FX rate.
    fx_trend = (fx / fx.shift(5)) - 1.0
    
    # Apply the macro tilt to the core microstructure signal.
    # Ranking ensures the influence of the regime factor is cross-sectionally stable.
    return signal * (1.0 + RANK(fx_trend))