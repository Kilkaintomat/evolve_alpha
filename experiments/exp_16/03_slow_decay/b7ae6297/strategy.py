from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, RANK, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-neutral idiosyncratic return (90-day window for stability)
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity filtering (inverse sensitivity)
    # Measures cost of liquidity; low-liquidity/high-impact stocks are filtered out
    amihud = abs(ret) / (value + 1e-12)
    inv_amihud = 1.0 / (EMA(amihud, 90) + 1e-12)

    # 3. Regime-switching macro tilt (USDRUB trend)
    # Sign the factor based on the 120-day trend of the FX rate
    usdrub_trend = (usdrub - SHIFT(usdrub, 120)) / (SHIFT(usdrub, 120) + 1e-12)
    macro_bias = np.sign(usdrub_trend)

    # 4. Construct raw signal using idiosyncratic return and liquidity weight
    # Combining with macro_bias ensures regime-aware positioning
    raw_signal = resid_ret * inv_amihud * macro_bias

    # 5. Long-window smoothing to minimize signal turnover
    # A 200-day EMA significantly reduces churn to meet the <10 turnover target
    smoothed_signal = EMA(raw_signal, 200)

    # 6. Cross-sectional RANK normalization
    # Final signal distribution is normalized to ensure stable book construction
    return RANK(smoothed_signal)