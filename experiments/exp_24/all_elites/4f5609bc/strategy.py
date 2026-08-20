from __future__ import annotations
import pandas as pd
from helper import TS_RANK, DECAYLINEAR, TS_CORR, TS_MEAN, DELTA
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary signals using unstack for cross-sectional processing
    vwap = panel['vwap'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    sector = panel['sector'].unstack('secid')
    
    # Calculate volume-normalized price-VWAP divergence to capture microstructure pressure
    # This interaction is more robust than raw returns and captures institutional flow
    price_pressure = (close / (vwap + 1e-9) - 1.0) * TS_MEAN(volume, 20)
    
    # Industry-neutralize the pressure to remove sector-wide macro factors
    neutral_pressure = INDNEUTRALIZE(price_pressure, sector)
    
    # Apply DECAYLINEAR to smooth the signal over 15 days to reduce turnover costs
    # while maintaining a recency-weighted bias for alpha discovery
    t1 = DECAYLINEAR(neutral_pressure, 15)
    
    # Calculate volume-value correlation trend to identify abnormal activity periods
    # This stabilizes the ranking compared to pure price momentum factors
    volume_trend = TS_CORR(value, DECAYLINEAR(close, 5), 10)
    
    # Combine the microstructure signal with volume trends, ranked cross-sectionally
    # The ranking forces a stable cross-sectional distribution and limits extreme values
    final_factor = TS_RANK(t1, 20) - TS_RANK(volume_trend, 10)
    
    return final_factor