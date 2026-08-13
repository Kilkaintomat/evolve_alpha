from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, TS_SUM, TS_CORR, SHIFT, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data fields for alpha construction
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # Macro-context for regime filtering
    
    # 1. Momentum Component: 60-day volatility-adjusted return to ensure stability
    # Extended window reduces turnover compared to the original 7-day sum
    mom = EMA(ret / (TS_STD(ret, 20) + 1e-9), 60)
    
    # 2. Microstructure Component: Correlation of VWAP and price lag
    # Use ZSCORE to keep the magnitude balanced against the momentum component
    micro = TS_CORR(vwap, SHIFT(c, 5), 60)
    
    # 3. Regime Filter: Trend of USDRUB over 20 bars
    # Captures macro-regime shifts; multiplying by sign of trend enhances signal in directional markets
    usdrub_trend = TS_SUM(usdrub.pct_change(), 20)
    regime_filter = np.sign(usdrub_trend)
    
    # 4. Composite Synthesis
    # Components are ZSCORE-normalized to ensure equal contribution to the final rank
    # regime_filter provides the macro-conditioned tilt
    raw_factor = regime_filter * (0.6 * ZSCORE(mom) + 0.4 * ZSCORE(micro))
    
    # 5. Final output: Rank to standardize the cross-section for the beta-neutral projection
    # Rank reduces sensitivity to extreme price/volume outliers
    return RANK(raw_factor)