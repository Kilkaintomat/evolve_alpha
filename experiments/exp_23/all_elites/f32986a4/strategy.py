from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price/volume data
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread estimation
    # Uses high/low price ratios over 2 days to estimate bid-ask spreads
    # This captures microstructure friction more effectively than static VWAP
    hl_ratio = np.log(high / low + 1e-6)**2
    spread = TS_MEAN(hl_ratio, 2)
    
    # 2. Volatility-Term Structure Filter
    # Ratio of 20-day to 252-day Parkinson volatility determines regime-specific alpha
    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_short = TS_MEAN(park, 20)
    vol_long = TS_MEAN(park, 252)
    vol_term_struct = vol_short / (vol_long + 1e-6)
    
    # 3. Mean Reversion Signal
    # Corwin-Schultz spread identifies assets likely to mean-revert due to friction
    # Inverted to prioritize assets exhibiting high friction (higher reversion probability)
    raw_signal = -1.0 * spread * vol_term_struct
    
    # 4. Boolean Liquidity Mask
    # Only include names with median turnover above a robust threshold
    med_val = val.rolling(60).median()
    liquid_mask = (med_val > 1e6).astype(float)
    
    # 5. Final Alpha Construction
    # Mask illiquid names to prevent trading in insufficient liquidity
    # Apply ZSCORE to normalize cross-section for long-only ranking
    final_signal = ZSCORE(raw_signal) * liquid_mask
    
    return final_signal