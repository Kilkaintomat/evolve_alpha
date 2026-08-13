from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract input data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')

    # 1. Microstructure component: Overnight gap (Open/Close ratio)
    # Captures jump-risk and short-term mean reversion potential
    gap = (o / c.shift(1)) - 1
    
    # 2. Flow pressure: Price deviation from VWAP
    # Measures institutional accumulation/distribution pressure
    flow_pressure = (c / vwap) - 1
    
    # 3. Combine signals and apply 90-day decay for persistence
    # Longer decay (90 days) reduces turnover compared to the original 20-day implementation
    raw_signal = DECAYLINEAR(flow_pressure + gap, 90)
    
    # 4. Volatility-scaling: Dampen signals in high-volatility regimes
    # Uses 60-day rolling returns volatility to scale the final output for risk-parity
    vol_scale = TS_STD(ret, 60)
    scaled_signal = raw_signal / (vol_scale + 1e-6)
    
    # 5. Liquidity weighting: Prioritize high turnover stocks
    # Increases execution efficiency by biasing towards liquid names
    liq_weight = vol / (EMA(vol, 60) + 1e-6)
    final_signal = scaled_signal * liq_weight
    
    # 6. Cross-sectional ranking
    # Final ranking for long-only book construction
    return RANK(final_signal)