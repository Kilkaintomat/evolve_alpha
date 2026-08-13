from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Decomposition of overnight and intraday alpha components
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Capture micro-friction via turnover-relative spread proxy
    # Uses range as a spread proxy weighted by turnover to isolate friction cost
    range_val = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = range_val * RANK(val)

    # 3. Residual Momentum with liquidity-beta adjustment
    # Interacting momentum with turnover to reduce style correlation with pure momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = resid_ret * RANK(val)
    alpha_core = 0.7 * RANK(momentum) + 0.3 * RANK(liq_beta)

    # 4. Dynamic Amihud liquidity thresholding (252-day percentile)
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Define dynamic thresholds using rolling percentile to adapt to regime shifts
    threshold = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - threshold)))

    # 5. Combined Signal with microstructure and gap components
    raw_signal = (alpha_core * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)

    # 6. Volatility regime gate using Parkinson range volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final cross-sectional normalization and smoothing
    # EMA window reduced to 3 to increase responsiveness to regime shifts
    return RANK(EMA(raw_signal * regime_gate, 3))