from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, LOG, DELTA, RANK, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide frames for cross-sectional operations.
    # Using adj_close for momentum and close for accurate gap calculation.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    to = panel['turnover'].unstack('secid')
    prev_c = c.shift(1)
    
    # 1. Volatility-normalized Overnight Gap Return
    # Captures directional overnight risk; scaled by 20d volatility to normalize signal conviction.
    gap_ret = (o - prev_c) / prev_c.replace(0, np.nan)
    vol_norm_gap = gap_ret / (TS_STD(gap_ret, 20) + 1e-9)
    
    # 2. Price-Volume Interaction with longer 60d lookback
    # Captures microstructure flow persistence; 60d window reduces high-frequency churn.
    vol_delta = DELTA(LOG(v), 5)
    interaction = TS_CORR(RANK(vol_delta), RANK(vol_norm_gap), 60)
    
    # 3. Dynamic Liquidity Scaling
    # Replaced hard clipping with a liquidity-based weight multiplier (rolling median turnover).
    # This ensures positions are scaled naturally by asset depth.
    liq_scaling = to.rolling(60).median()
    
    # 4. Composite Factor Synthesis
    # Final factor combines the interaction signal with liquidity scaling.
    # Using ZSCORE for stable cross-sectional distribution.
    raw_factor = ZSCORE(interaction) * liq_scaling
    
    return raw_factor