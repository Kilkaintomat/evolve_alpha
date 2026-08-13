from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary series and align as wide frame (begin x secid)
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Capture overnight information leakage via normalized intraday gap
    # Using gap relative to close to identify overnight sentiment shifts
    gap = (open_price - close.shift(1)) / (close.shift(1) + 1e-12)
    
    # 2. Capture price-volume pressure (divergence between trade price and execution cost)
    # Signs potential mean reversion when close deviates from vwap under volume load
    volume_pressure = (close - vwap) / (vwap + 1e-12)
    
    # 3. Combine components into a structural alpha
    # We treat absolute volume-weighted pressure as a volatility/liquidity proxy
    # The gap provides the directional overnight momentum/reversal bias
    raw_alpha = gap * RANK(volume_pressure * volume)
    
    # 4. Smooth signal using DECAYLINEAR (20-day) to reduce turnover and increase rank ICIR stability
    # This ensures that entries are persistent rather than high-frequency noise
    smoothed_alpha = DECAYLINEAR(raw_alpha, 20)
    
    # Return the cross-sectional rank of the smoothed signal
    return RANK(smoothed_alpha)