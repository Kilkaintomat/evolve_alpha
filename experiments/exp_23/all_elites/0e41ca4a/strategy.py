from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Improved Gap Alpha: Capture overnight reversal; increased smoothing to 60 to reduce churn
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = DECAYLINEAR(overnight_ret - intraday_ret, 60)

    # 2. Non-linear microstructure cost: Sigmoid-based penalty for extreme illiquidity
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
    liq_penalty = 1.0 / (1.0 + np.exp(5.0 * (ZSCORE(spread_proxy) - 1.0)))

    # 3. Residual Momentum with path-quality filter (RSQUARE_T)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60) * RSQUARE_T(ret, 60)

    # 4. Macro regime modulator: Dampen factor when USDRUB is volatile
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 5. Combined Signal: Reduced gap weighting and integrated liq_penalty
    raw_signal = (RANK(momentum) * regime_adj) - (0.2 * liq_penalty) + (0.2 * RANK(gap_alpha))

    # 6. Stable Parkinson Regime adjustment: Sigmoid instead of ZSCORE to avoid sensitivity to noise
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = EMA(parkinson**2, 90)
    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (vol_proxy / vol_proxy.rolling(252).mean() - 1.0)))

    # 7. Final smoothing: Increased response window to minimize turnover
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 45))