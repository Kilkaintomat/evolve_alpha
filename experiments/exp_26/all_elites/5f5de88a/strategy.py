from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE, TS_MEAN, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Multi-horizon momentum to capture diverse trends
    mom_20 = (c / c.shift(20)) - 1
    mom_60 = (c / c.shift(60)) - 1
    mom_120 = (c / c.shift(120)) - 1
    momentum = (mom_20 * 0.2) + (mom_60 * 0.5) + (mom_120 * 0.3)
    
    # 2. Short-term reversal (1-5 day) to capture microstructure mean reversion
    reversal = -1.0 * ret.rolling(5).mean()
    
    # 3. Macro regime filter: use sign of 60-day change for robustness
    macro_regime = SIGN(DELTA(usdrub, 60))
    
    # 4. Liquidity filter: ZSCORE stabilized volume relative to 60-day mean
    avg_v = TS_MEAN(v, 60)
    rel_v = ZSCORE(v / (avg_v + 1e-9))
    
    # 5. Combined alpha: momentum and reversal modulated by regime and liquidity
    # Increase EMA span from 20 to 50 to reduce signal turnover as suggested
    raw_alpha = (momentum + reversal) * macro_regime * rel_v
    smoothed = EMA(raw_alpha, span=50)
    
    # 6. Final cross-sectional normalization
    return ZSCORE(smoothed)