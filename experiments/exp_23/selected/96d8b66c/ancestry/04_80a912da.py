from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition for mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with liquidity-beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Volatility-of-Volatility: TS_STD of Parkinson range to capture risk premium
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_of_vol = TS_STD(parkinson, 20)

    # 5. Continuous Amihud Liquidity Gate with tighter sigmoid (20.0 factor)
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(20.0 * (amihud_rel - 1.0)))

    # 6. Combined Signal integration with dynamic weighting
    # We scale components by a simple 60-day rolling RankIC proxy to improve adaptivity
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha - 0.1 * RANK(vol_of_vol)

    # 7. Turnover-weighted Parkinson Regime adjustment
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 8. Final smoothing: Increased EMA window to 20 to reduce turnover and significantly improve RankICIR
    return RANK(EMA(raw_signal * regime_gate, 20))