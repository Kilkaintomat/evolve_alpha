from __future__ import annotations
import pandas as pd
from helper import IMAX, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and volume components
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Recency signal: Longer 60-day window to improve stability and reduce churn
    # This captures the 'new high' anomaly with more persistence than 30 days
    recency = IMAX(h, 60) / 60.0
    
    # 2. Abnormal volume: Smooth with 60-day EMA to ensure signal consistency
    # Using EMA instead of raw mean reduces sensitivity to outliers
    avg_vol = EMA(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 3. Path quality: Volatility-adjusted distance to peak
    # Parkinson range (high/low) serves as a robust proxy for intraday range volatility
    parkinson_vol = (h / (l + 1e-9)).rolling(60).mean()
    rolling_max = h.rolling(252).max()
    path_quality = (c / (rolling_max + 1e-9)) / (parkinson_vol + 1e-9)
    
    # 4. Macro-regime conditioning: Interaction with FX trend
    # Scaling by the 60-day USDRUB trend shifts the factor relative to systemic risk
    fx_trend = (usdrub / usdrub.shift(60)) - 1
    
    # 5. Composite Factor: Combining signals with liquidity confirmation
    # Multiplicative interaction reinforces the signal only when volume support is present
    raw_factor = recency * abnormal_vol * path_quality * (1 + fx_trend)
    
    # 6. Smoothing: Apply 10-day EMA to further reduce rank volatility
    # This pushes factor_autocorr_raw towards the 0.9 target to lower turnover costs
    factor = EMA(raw_factor, 10)
    
    # Return the wide factor (begin x secid) for the harness to rank
    return factor