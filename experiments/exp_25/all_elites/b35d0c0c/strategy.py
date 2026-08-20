from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and volume metrics for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Price-VWAP divergence: Captures liquidity exhaustion as price moves away from the daily average.
    # Using a simple divergence filter allows for mean-reversion signals in liquid names.
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Abnormal volume: Detects shifts in institutional liquidity flow.
    # Normalization against 60-day mean reduces sensitivity to transient spikes.
    adv60 = TS_MEAN(volume, 60)
    abn_vol = volume / (adv60 + 1e-9)
    
    # 3. Volume-Price Conviction: Uses returns-volume correlation to validate trend strength.
    # This helps filter out noise-induced pressure signals.
    conviction = CORR(RANK(ret), RANK(volume), 20)
    
    # 4. Integrate signals using a 60-day decay to enforce persistence.
    # The longer horizon (60 days) is aimed at reducing signal churn and turnover costs.
    raw_alpha = (pressure * abn_vol * conviction)
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # 5. Final output as cross-sectional rank preserves relative positioning
    # without requiring rigid scaling parameters that often introduce artifacts.
    return RANK(smoothed_alpha)