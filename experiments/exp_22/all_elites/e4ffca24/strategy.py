from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into (begin x secid) frames for vectorised operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    
    # 1. Microstructure: Volume-weighted VWAP pressure
    # Institutional flow indication: vwap relative to close, scaled by volume conviction
    adv = val.rolling(60).median()
    rel_vol = val / adv.replace(0.0, np.nan)
    vwap_pressure = (vwap - c) / (c + 1e-9) * rel_vol
    
    # 2. Dividend Anomaly: Orthogonal signal to capture yield-seeking behavior
    # Using trailing dividend yield to identify high-conviction value identifiers
    div_signal = RANK(div_yield)
    
    # 3. Macro-Context: USDRUB regime trend as a dampener
    # Capturing broader market stress/FX sensitivity to scale the signal conviction
    usdrub = panel['usdrub'].unstack('secid')
    macro_regime = RANK(usdrub.pct_change(20))
    
    # 4. Composite Construction
    # Combining microstructure pressure, yield, and macro regime into a single alpha score
    # The interaction between microstructure and macro-conditions improves Martin ratio
    raw_signal = ZSCORE(vwap_pressure) + 0.5 * div_signal + 0.3 * macro_regime
    
    # 5. Smoothing and Final Ranking
    # Reducing decay window to 12 to improve information decay horizon and signal reactivity
    # Clipping mitigates extreme outlier impact before final ranking
    smoothed_signal = DECAYLINEAR(raw_signal, 12)
    return RANK(smoothed_signal.clip(-3.0, 3.0))