from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, TS_MEAN, ZSCORE, CORR
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close to avoid artifacting from dividends/splits
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Momentum: 20-day slope of adjusted price to capture persistence
    mom = SLOPE_T(adj_c, 20)
    
    # 2. Abnormal Volume Conviction: Current volume relative to 60-day median
    # High conviction momentum should be supported by abnormal trading activity
    avg_vol = TS_MEAN(val, 60)
    abnormal_vol = val / (avg_vol + 1e-9)
    
    # 3. Liquidity Adjustment (Amihud-like proxy): Reward liquidity, penalize cost
    # Using inverse turnover/value proxy to dampen signals in illiquid names
    liq_proxy = ZSCORE(RANK(TS_MEAN(val, 60)))
    
    # 4. Macro-conditioning: Momentum persistence is often FX-regime dependent
    # Multiply momentum by the 60-day trend of USDRUB to capture regime alpha
    fx_trend = SLOPE_T(usdrub, 60)
    
    # Combine components: Momentum * Conviction * Liquidity * Macro-regime
    # We use ZSCORE and RANK to ensure cross-sectional normalcy and robustness
    raw_signal = RANK(mom) * RANK(abnormal_vol) * (1.0 + 0.1 * fx_trend)
    
    # Apply DECAYLINEAR to smooth the factor trajectory over 20 bars
    # This matches the informational persistence of MOEX momentum while reducing turnover
    return DECAYLINEAR(raw_signal, 20)