from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate beta-residual return to isolate idiosyncratic alpha
    # Trailing 250-bar window provides stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # VWAP deviation: (price - vwap) / vwap
    # High values suggest relative over-extension against traded volume
    vwap_dev = (close - vwap) / (vwap + 1e-9)
    
    # Macro-conditioning: USDRUB trend signal
    # Captures regime sensitivity to FX shocks
    usdrub = panel['usdrub'].groupby(level='begin').first()
    fx_trend = usdrub.pct_change(60).rolling(60).mean()
    
    # Combine idiosyncratic return and price-volume divergence
    # Apply heavy smoothing to reduce churn and execution costs
    raw_signal = resi_ret * (1.0 - vwap_dev)
    smoothed_signal = EMA(raw_signal, 60)
    
    # Apply macro tilt by scaling with FX trend
    # Cross-sectional ranking via ZSCORE provides stable output
    final_factor = smoothed_signal.mul(fx_trend, axis=0)
    return ZSCORE(final_factor)