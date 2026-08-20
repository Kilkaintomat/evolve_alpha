from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum with lead-lag interaction: regress resid_ret on lagged mkt
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Capture delayed information diffusion by regressing residuals against previous day's market move
    lead_lag = REGBETA(resid_ret, mkt.shift(1), 20)
    momentum = DECAYLINEAR(resid_ret, 40) * (1.0 + RANK(lead_lag))

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Dynamic Amihud-shock intensity to detect liquidity dry-ups
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Use a sharper decay to highlight sudden liquidity shocks
    liq_shock = EMA(amihud_rel, 5)
    liq_gate = 1.0 / (1.0 + np.exp(15.0 * (liq_shock - 1.5)))

    # 4. Long-term mean reversion factor to provide style diversity
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Parkinson volatility regime gate
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 6. Combined Signal construction
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * RANK(long_term_rev)

    # 7. Final smoothing: EMA window 10 to balance stability vs responsiveness
    return RANK(EMA(raw_signal * regime_gate, 10))