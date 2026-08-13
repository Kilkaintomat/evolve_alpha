from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Lead-Lag mechanism: idiosyncratic response to lagged market return
    # Capture sensitivity to market moves without direct beta exposure
    beta = REGBETA(ret, mkt_ret, 60)
    lagged_mkt = mkt_ret.shift(1)
    # Compute idiosyncratic drift relative to market
    alpha_drift = ret - beta * mkt_ret
    # Lead-lag interaction signal
    raw_signal = alpha_drift * lagged_mkt
    
    # 2. Macro-regime filter: modulate alpha by FX trend
    # Scale signal by USDRUB drift to adapt to currency-linked volatility regimes
    fx_trend = (usdrub / usdrub.shift(20)) - 1.0
    macro_scaled_signal = raw_signal * np.sign(fx_trend)
    
    # 3. Robust normalization
    # Use RANK to suppress extreme outliers that hurt Sharpe and Martin ratios
    ranked_signal = RANK(macro_scaled_signal)
    
    # 4. Turnover reduction
    # Significant smoothing to bring annual turnover within 10x range
    # 30-bar window provides substantial stability over standard 10-bar EMAs
    smooth_signal = DECAYLINEAR(ranked_signal, 30)
    
    return RANK(smooth_signal)