from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, CORR, LOG, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    adj = panel['adj_close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Parkinson Volatility: Use H/L range to normalize momentum strength
    # This captures volatility better than simple return standard deviation
    parkinson_vol = ((LOG(high) - LOG(low)) ** 2).rolling(20).mean()
    
    # 2. Momentum calculation with volatility adjustment
    # Normalize returns by the rolling range to ensure we capture high-signal-to-noise moves
    ret = adj.pct_change(fill_method=None)
    momentum = EMA(ret, 20) / (parkinson_vol + 1e-9)
    
    # 3. Macro Regime Conditioning: Sensitivity to USDRUB trend
    # Multiply momentum by recent FX correlation to tilt away from unfavorable regimes
    # This provides a structural diversity that simple momentum lacks
    fx_trend = usdrub.pct_change(20)
    macro_signal = momentum * fx_trend.rolling(20).mean()
    
    # 4. Smooth and normalize for long-only book harness
    # ZSCORE ensures stable ranking distributions across the universe
    # We use a 10-day EMA to reduce lag compared to the 20-day parent window
    final_signal = ZSCORE(EMA(macro_signal, 10))
    
    return RANK(final_signal)