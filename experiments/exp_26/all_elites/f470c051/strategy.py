from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK, EMA, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price/macro data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Decomposition: Overnight vs Intraday performance
    # Overnight gap captures institutional sentiment; intraday trend reflects microstructure dynamics.
    overnight = (open_p / SHIFT(close, 1)) - 1
    intraday = (close / open_p) - 1
    
    # 2. Volatility Component: Parkinson Range normalized as cross-sectional rank
    # Captures intraday range-based vol, ranked to avoid static threshold issues.
    parkinson = (high / (low + 1e-12)).apply(lambda x: (x**2) / 4 / 0.693).rolling(20).mean()
    vol_rank = RANK(parkinson)
    
    # 3. Macro-Conditioning: USDRUB sensitivity
    # Correlate returns with FX to gauge currency sensitivity, biasing against/for names.
    ret = close.pct_change(1)
    fx_ret = usdrub.pct_change(1)
    macro_bias = CORR(ret, fx_ret, 20)
    
    # 4. Composite signal creation
    # Mix of overnight-intraday spread, macro influence, and relative volatility penalty.
    # Using ZSCORE for stable cross-sectional dispersion.
    raw_signal = (overnight - intraday) + (macro_bias * 0.5) - (vol_rank * 0.3)
    
    # 5. Smooth to reduce churn (improve factor_autocorr_raw)
    # EMA span 15 provides a better decay profile than span 10 for this signal logic.
    smoothed = EMA(raw_signal, span=15)
    
    # Final output as cross-sectional rank to ensure long-short book stability.
    return ZSCORE(smoothed)