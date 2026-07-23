from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Isolate idiosyncratic return (beta-neutral) using 63 bars.
    # Beta-neutralization removes market noise from the momentum signal.
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Compute relative volume surge.
    # Abnormal volume measures conviction in the idiosyncratic return.
    avg_vol = EMA(volume, 63)
    liq_surge = volume / (avg_vol + 1e-12)

    # 3. Combine momentum and liquidity surge.
    # Multiplicative interaction amplifies trends when supported by volume.
    raw_factor = resid_ret * liq_surge

    # 4. Smooth the signal using an EMA.
    # 63 bars strikes a balance between turnover stability and regime recency.
    smoothed_signal = EMA(raw_factor, 63)

    # 5. Impute NaNs with cross-sectional mean.
    # Maintains cross-sectional coverage without artificially suppressing dispersion.
    cs_mean = smoothed_signal.mean(axis=1)
    smoothed_signal = smoothed_signal.apply(lambda row: row.fillna(cs_mean), axis=0)

    # 6. Apply ZSCORE for cross-sectional ranking.
    # Ensures the factor is standard-normal and suitable for the top-K harness.
    return ZSCORE(smoothed_signal)