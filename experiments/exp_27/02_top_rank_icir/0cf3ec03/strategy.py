from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, SIGN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary signals using adjusted close for return-based metrics
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    fx_ret = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure Alpha: VWAP deviation smoothed over 60 days to reduce churn
    # Using DECAYLINEAR to improve persistence and decrease turnover signature
    vwap_dev = DECAYLINEAR(c / vw - 1, 60)

    # 2. Residualization: Remove market beta estimated on 60 bars for dynamic regime-alignment
    # Using a shorter window than 250 to capture regime-specific beta shifts more dynamically
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    residual_alpha = vwap_dev - beta * mkt_ret

    # 3. Regime Filter: Condition signal on FX trend behavior using SIGN switch
    # This forces the signal to amplify directionality only when FX trend persists
    fx_trend = DECAYLINEAR(fx_ret, 60)
    combined_signal = residual_alpha * SIGN(fx_trend)

    # 4. Final smoothing to reduce signal autocorrelation and align with trading costs
    # A 5-day EMA ensures persistence for the T+1 execution lag
    smoothed_factor = EMA(combined_signal, 5)

    # 5. Normalization: SCALE and ZSCORE to ensure cross-sectional cross-consistency
    return SCALE(ZSCORE(smoothed_factor))