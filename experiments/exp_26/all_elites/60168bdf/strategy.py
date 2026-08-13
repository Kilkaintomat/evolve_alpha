from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK, TS_SUM, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread approximation using High/Low range
    # This captures implicit trading costs/liquidity pressure; wide ranges imply higher costs
    spread = (high / (low + 1e-12)).apply(lambda x: (x**0.5 - 1)**2).rolling(20).mean()
    
    # 2. Liquidity: Abnormal Volume using 60-day moving average
    # Normalizing volume isolated structural liquidity shocks from seasonal trends
    avg_vol = TS_SUM(volume, 60) / 60
    abnormal_vol = volume / (avg_vol + 1e-12)
    
    # 3. Factor Construction: Liquidity pressure signal
    # Higher spreads combined with high normalized volume often indicate institutional order flow impact
    raw_signal = spread * abnormal_vol
    
    # 4. Smoothing: EMA reduces turnover and improves signal-to-noise ratio
    # 20-day span is chosen to balance persistence and responsiveness
    signal = EMA(raw_signal, 20)
    
    # 5. Normalization: ZSCORE ensures stable cross-sectional positioning
    # Forces the factor into a consistent distribution across names
    return ZSCORE(signal)