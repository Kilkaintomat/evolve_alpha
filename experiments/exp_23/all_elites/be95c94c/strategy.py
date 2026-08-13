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

    # 1. Capture overnight microstructure mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Corwin-Schultz spread estimator (2-day proxy for spread)
    # Captures microstructure frictions independent of return-momentum
    hl_ratio = np.log(high / (low + 1e-9))**2
    cs_spread = hl_ratio.rolling(2).mean()

    # 3. Residual momentum with R^2-based path quality filter (20-day window)
    # Shortened to 20 days to improve responsive alpha capture
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 20) * RANK(RSQUARE_T(resid_ret, 60))

    # 4. Low-volatility anomaly: negative rank of 20-day Parkinson range
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    low_vol = -RANK(EMA(parkinson, 20))

    # 5. Macro-regime adjustment for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 6. Combined signal with optimized weights
    # Added CS Spread to diversify away from saturated momentum/gap factors
    raw_signal = (0.3 * RANK(momentum) + 0.2 * RANK(gap_alpha) + 0.3 * low_vol - 0.2 * RANK(cs_spread)) * regime_adj

    # 7. Final smoothing: 12-bar window to balance persistence and signal decay
    return RANK(DECAYLINEAR(raw_signal, 12))