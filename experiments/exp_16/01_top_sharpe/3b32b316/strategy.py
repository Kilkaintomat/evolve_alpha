from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Isolate idiosyncratic return (beta-neutral) using 63 bars
    # Beta-neutralization removes market noise from the momentum signal
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Compute relative turnover surge (liquidity intensity)
    # Normalizing by shares outstanding creates a scale-invariant measure
    avg_turnover = EMA(turnover, 63)
    liq_surge = turnover / (avg_turnover + 1e-12)

    # 3. Macro-conditional filter: USDRUB trend influence
    # Multiply by the long-term trend of FX to adjust sensitivity to currency risk
    fx_trend = usdrub / usdrub.shift(63)
    
    # 4. Combine idiosyncratic return with liquidity intensity and macro-trend
    # Multiplicative interaction amplifies trends supported by turnover, weighted by FX
    raw_factor = resid_ret * liq_surge * fx_trend

    # 5. Smooth the signal using a 63-bar EMA to improve rank autocorrelation
    # Increasing the window reduces turnover to meet the target of ~10x
    smoothed_signal = EMA(raw_factor, 63)

    # 6. Impute NaNs with cross-sectional mean to preserve universe coverage
    cs_mean = smoothed_signal.mean(axis=1)
    smoothed_signal = smoothed_signal.apply(lambda row: row.fillna(cs_mean), axis=0)

    # 7. Apply ZSCORE for cross-sectional ranking suitability
    # Standardizing makes the signal robust for top-K selection in the harness
    return ZSCORE(smoothed_signal)