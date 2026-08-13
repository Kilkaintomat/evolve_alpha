from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for efficient cross-sectional operations
    adj_close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Friction: Corwin-Schultz spread proxy (high-low spread)
    # Captures liquidity demand/supply frictions as a signal conditioner
    spread = (np.log(high / low))**2
    cond_alpha = 1.0 / (EMA(spread, 20) + 1e-9)
    
    # 2. Regime Filter: USDRUB drift as a macro-contextual switch
    # Scales alpha based on the recent trend of the FX rate to manage regime risk
    macro_trend = usdrub / usdrub.shift(60) - 1.0
    regime_filter = np.sign(macro_trend)

    # 3. Volatility-Adjusted Momentum component
    # Standardized momentum normalized by volatility
    ret20 = adj_close / adj_close.shift(20) - 1.0
    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)
    
    # 4. Overnight Alpha: Intraday/Overnight microstructure gap
    # Separating this component allows for cleaner regime conditioning
    overnight_gap = np.log(open_px / adj_close.shift(1))
    
    # 5. Composite Factor Synthesis: Combining alpha with microstructure and macro conditioning
    # Using ZSCORE ensures equal cross-sectional contribution
    raw_factor = (ZSCORE(vol_adj_mom) + ZSCORE(overnight_gap)) * ZSCORE(cond_alpha) * regime_filter
    
    # 6. Smoothing: Use a longer EMA window to reduce signal churn/turnover costs
    # Stabilization improves the net PnL by reducing slippage
    return EMA(raw_factor, 60)