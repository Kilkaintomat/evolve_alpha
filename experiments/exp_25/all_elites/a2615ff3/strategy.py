from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core metrics: close, turnover, and range prices
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Amihud-inspired liquidity signal: |ret| / turnover
    # This captures the price impact of trading volume, a proxy for microstructure exhaustion.
    ret = c.pct_change(fill_method=None)
    price_impact = (ret.abs() / (v + 1e-6))
    
    # 2. Parkinson Volatility: (H-L) / C
    # Direct range-based volatility captures intraday noise without need for rolling variance.
    # We add 1e-9 to prevent division by zero.
    parkinson = (h - l) / (c + 1e-9)
    
    # 3. Macro regime sentiment: 20-day FX trend
    # Shortened the trend window to better align with faster macro regime shifts.
    fx_trend = (fx / fx.shift(20)) - 1.0
    
    # 4. Integrate components
    # Combining liquidity impact with volatility damping. High volatility dampens the signal intensity.
    # Volatility is inverted so higher volatility results in lower signal weight.
    vol_damp = 1.0 / (1.0 + parkinson)
    raw_signal = price_impact * vol_damp * fx_trend

    # 5. Temporal smoothing: EMA(20)
    # Increased span to 20 to reduce signal turnover and address high autocorrelation.
    smoothed_signal = EMA(raw_signal, span=20)

    # 6. Final cross-sectional rank for stable long-only book weights
    # Using RANK ensures the factor is cross-sectionally robust.
    return RANK(smoothed_signal)