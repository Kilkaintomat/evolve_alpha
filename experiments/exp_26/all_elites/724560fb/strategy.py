from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity data for microstructure analysis
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Microstructure friction: Corwin-Schultz proxy using log range squared
    # This captures price dispersion as a proxy for liquidity frictions.
    # Using log(h/l)^2 as a robust range volatility measure.
    log_range = (h / l).apply(lambda x: x.apply(lambda y: 0 if y <= 0 else (y**2)))
    spread_proxy = log_range

    # 2. Abnormal liquidity adjustment: volume rel to 60-bar mean
    # Adding an interaction with turnover to isolate liquidity-driven price moves.
    avg_v = TS_MEAN(v, 60)
    rel_v = v / (avg_v + 1e-9)
    
    # 3. Combine friction signal with volume interaction
    # We prioritize stocks where price volatility is amplified by liquidity shocks.
    signal = spread_proxy * rel_v
    
    # 4. Smoothing: EMA(40) to reduce signal turnover and address IC decay.
    # This aligns the factor with the target of low-churn, persistent signals.
    smoothed_signal = EMA(signal, 40)
    
    # 5. Normalization: ZSCORE per cross-section ensures that the factor
    # maintains consistent distributional properties over time.
    return ZSCORE(smoothed_signal)