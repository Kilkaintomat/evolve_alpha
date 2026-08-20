from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, DECAYLINEAR, RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data from panel
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['turnover'].unstack('secid')

    # 1. Microstructure component: Overnight gap (Open/Close ratio)
    # Captures jump-risk and short-term mean reversion potential
    gap = (o / c.shift(1)) - 1
    
    # 2. Flow pressure: Price deviation from VWAP
    # Measures institutional accumulation/distribution pressure
    flow_pressure = (c / vwap) - 1
    
    # 3. Combine signals multiplicatively to filter out conflicting signals
    # Only capture gaps that align with institutional flow pressure conviction
    raw_signal = gap * flow_pressure
    
    # 4. Volatility-scaling: Parkinson range volatility filter
    # Apply ZSCORE to normalize the volatility component before usage in denominator
    parkinson_vol = ((h / l).apply(lambda x: x.apply(lambda v: (v**2)))).rolling(60).mean()**0.5
    scaled_signal = raw_signal / (ZSCORE(parkinson_vol) + 1.0)
    
    # 5. Liquidity weighting: Relative liquidity strength
    # Use RANK for uniform distribution to avoid sensitivity to extreme turnover outliers
    liq_weight = RANK(vol) / (RANK(EMA(vol, 60)) + 1e-6)
    
    # 6. Apply 30-day decay for faster signal response to market phase
    # Reduced from 120 to balance turnover costs vs information decay
    final_signal = DECAYLINEAR(scaled_signal * liq_weight, 30)
    
    # 7. Cross-sectional ranking for robust long-only book construction
    return RANK(final_signal)