from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure component: Overnight mean reversion
    overnight = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight - intraday)

    # 2. Liquidity cost proxy (spread) normalized by median value
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)

    # 3. Residual momentum with R^2-based path quality filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60) * RANK(RSQUARE_T(resid_ret, 60))

    # 4. Parkinson volatility for dynamic weighting (inverse vol scaling)
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    inv_vol = 1.0 / (EMA(parkinson, 20) + 1e-6)

    # 5. Combined Signal with volatility-aware weighting
    # Scaling components by inverse volatility reduces noisy signal spikes
    raw_signal = (RANK(momentum) * 0.4 + RANK(gap_alpha) * 0.3 - RANK(spread_proxy) * 0.3) * inv_vol

    # 6. Macro-regime adjustment for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 10)

    # 7. Final smoothing: 21-bar DECAYLINEAR to lower churn/turnover penalty
    # 21 bars balances persistence while still capturing alpha decay
    return RANK(DECAYLINEAR(raw_signal * regime_adj, 21))