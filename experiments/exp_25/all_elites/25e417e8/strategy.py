from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary market data for microstructure and macro-conditioning
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Liquidity-adjusted volume shock: value / volume is a price proxy,
    # but we normalize it against its own recent mean to find abnormal shifts
    # in institutional interest (Amihud-style microstructure friction).
    # 1e-9 prevents division by zero.
    avg_val = TS_MEAN(val, 60)
    vol_shock = val / (avg_val + 1e-9)
    
    # Macro-Conditioning: Capture the regime using USDRUB 60-bar drift.
    # This allows the strategy to adapt to currency-sensitive market regimes.
    # Using SIGN() ensures the macro trend acts as a directional multiplier.
    macro_regime = SIGN(usdrub - usdrub.shift(60))
    
    # Combine microstructure shock with macro regime scaling.
    # Multiplicative interaction ensures the signal is filtered by current regime.
    raw_alpha = vol_shock * macro_regime
    
    # Persistence Enforcement: Use 60-bar linear decay to smooth the signal.
    # This reduces signal churn and keeps annual turnover below the penalty threshold.
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # Cross-sectional RANK is robust to outliers and prepares a signal
    # for the long-only book, effectively using the top names for investment.
    return RANK(smoothed_alpha)