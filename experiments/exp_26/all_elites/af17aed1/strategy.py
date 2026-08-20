from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, SHIFT, REGBETA, DECAYLINEAR, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract data series as wide frames
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # Exogenous context

    # 1. Beta-neutralization for idiosyncratic alpha
    # Estimate trailing 252-bar beta to isolate residual returns
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure/Liquidity component: Amihud-style impact measure
    # Illiquidity proxy: |residual return| / ruble turnover
    # Lower values imply higher liquidity, so we invert or ZSCORE for rank consistency
    illiquidity = abs(res_ret) / (value + 1e-6)

    # 3. Decay-weighted momentum processing
    # Use DECAYLINEAR to emphasize recent momentum over 60-day horizon
    momentum = DECAYLINEAR(res_ret, 60)
    
    # 4. Integrate macro-conditioning
    # Adjust factor sign based on 20-day USDRUB trend to capture regime shifts
    usdrub_trend = (usdrub - SHIFT(usdrub, 20)) / SHIFT(usdrub, 20).replace(0, 1)
    macro_mod = (usdrub_trend > 0).astype(int) * 2 - 1

    # 5. Combine and normalize
    # Use ZSCORE to prevent component weight dominance found in SCALE
    factor = ZSCORE(momentum) - 0.5 * ZSCORE(illiquidity)
    
    # Apply macro-regime filter
    return factor * macro_mod