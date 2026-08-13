from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for microstructure and flow analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)
    
    # 1. VWAP Pressure: measure mean reversion to daily volume-weighted price (60-day EMA to smooth)
    pressure = EMA(close / vwap - 1, 60)
    
    # 2. Abnormal Volume: filter for high-conviction liquidity days
    avg_vol = EMA(volume, 60)
    vol_factor = volume / avg_vol
    
    # 3. Overnight Gap: capture microstructure sensitivity using open-to-close jumps
    gap = open_p / prev_close - 1
    
    # 4. Macro Context: Use USDRUB as a trend-regime conditioner to avoid style-crowding
    usdrub = panel['usdrub'].unstack('secid')
    macro_regime = EMA(usdrub.pct_change(20), 60)
    
    # Combine into a composite alpha: Pressure * Volume * Gap * Macro
    # Using multiplication to ensure high sensitivity only when all conditions align
    raw_alpha = pressure * vol_factor * gap * macro_regime
    
    # Final cross-sectional ranking to ensure beta-neutral book compatibility
    return RANK(raw_alpha)