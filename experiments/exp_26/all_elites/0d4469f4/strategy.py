from __future__ import annotations
import pandas as pd
from helper import TS_CORR, ZSCORE, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract core data frames for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 2. Microstructure: VWAP Pressure captures price deviation from daily volume benchmark
    # Smoothing reduces sensitivity to intraday noise and lowers turnover
    vwap_pressure = EMA(c / (vwap + 1e-12) - 1.0, 40)

    # 3. Macro Regime: Compute correlation with BRENT to capture energy-linked price regimes
    # This introduces a non-directional macro-conditioning factor distinct from standard momentum
    macro_regime = TS_CORR(ret, brent, 60)
    
    # 4. Volatility-scaled Momentum: capture direction with volatility damping
    # Using 60-day STD ensures the factor is not biased towards high-vol junk
    dc = c.pct_change(fill_method=None)
    vol_dampened_momentum = dc / (TS_STD(dc, 60) + 1e-12)
    
    # 5. Combined Signal: Interaction of microstructure and macro-regime sensitivity
    # Layering these signals targets higher cross-sectional predictive power (RankIC improvement)
    combined_signal = ZSCORE(vwap_pressure * 0.4 + macro_regime * 0.3 + vol_dampened_momentum * 0.3)
    
    # Return final Z-score to normalize across the cross-section for stable beta-neutral B2 book construction
    return combined_signal