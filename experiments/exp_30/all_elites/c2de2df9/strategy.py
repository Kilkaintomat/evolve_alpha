from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_close = panel['adj_close'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')
    
    # 1. Microstructure: Intraday liquidity pressure measured by VWAP deviation
    # A low vwap/close ratio indicates price was pushed significantly above average trade price, often mean-reverting
    vwap_pressure = vwap / (close + 1e-9)
    
    # 2. Volume conditioning: detect abnormal institutional activity
    # Use a 60-bar rolling mean to detect relative volume shocks
    vol_ma = volume.rolling(60).mean()
    vol_shock = volume / (vol_ma + 1e-9)
    
    # Combine microstructure with volume shock
    # Revert the pressure signal conditioned by institutional volume
    raw_signal = -1.0 * (vwap_pressure - 1.0) * vol_shock
    
    # 3. Macro regime-switching: adjust alpha sign based on interest rate trends
    # Helps adapt the signal to changing liquidity and borrowing environments
    macro_bias = SIGN(DELTA(ruonia, 20))
    macro_adjusted_signal = raw_signal * macro_bias
    
    # 4. Persistence enforcement: Use a long decay window to minimize churn
    # 250 bars (approx 5 weeks) stabilizes rank relative to the T+1 commission lag
    smoothed_signal = DECAYLINEAR(macro_adjusted_signal, 250)
    
    # Cross-sectional ranking for the long-only book
    return ZSCORE(smoothed_signal)