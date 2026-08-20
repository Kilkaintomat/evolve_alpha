from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, TS_RANK, TS_SKEW

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Faster Macro Regime: 20-day volatility to adapt quickly to regime changes
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(20).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(20).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Institutional Flow: VWAP divergence scaled by rank of value turnover
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Residual Momentum: Idiosyncratic component with 252-day decay for stability
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Relative Liquidity Gap: Capture liquidity-driven reversals using 60-day window
    # Comparing current turnover to its median to find liquidity shocks
    liq_gap = turnover / (turnover.rolling(60).median() + 1e-6)

    # 5. Path Quality: Non-volatility metric to reduce style bias
    # Using skewness of returns as a stable proxy for price path quality
    path_quality = TS_SKEW(ret, 60)

    # 6. Volatility Scaling: Dampen signals during instability periods
    ret_vol = TS_STD(ret, 60)
    vol_scale = 1.0 / (ret_vol + 1e-6)

    # 7. Composite Alpha Construction
    # Integrating liquidity gap and path quality with momentum
    raw_signal = (momentum - 0.1 * vwap_signal + 0.05 * liq_gap) * regime_adj * vol_scale * path_quality

    # 8. Final cross-sectional normalization
    return ZSCORE(raw_signal)