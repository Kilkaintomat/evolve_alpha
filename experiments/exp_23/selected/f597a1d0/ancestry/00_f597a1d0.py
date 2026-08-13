from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Component Alpha: Overnight vs Intraday Gap
    # Scaled by ZSCORE to ensure consistent magnitude across assets
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Institutional pressure: Price-VWAP imbalance using relative volume
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val / val.rolling(60).mean())

    # 3. Residual Momentum: Reactive 20/40 blend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 4. Cross-sectional lead-lag to capture predictive market-alpha relationships
    lead_lag = REGBETA(resid_ret, mkt.shift(1), 20)

    # 5. Microstructure: Normalized spread estimator
    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))

    # 6. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))

    # 7. Combined signal with lead-lag and microstructure penalty
    raw_signal = RANK(momentum) * liquidity_gate - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * spread_est + 0.15 * RANK(lead_lag)

    # 8. Parkinson proxy: relaxed linear gate to replace rigid clip
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, 3.0))

    # 9. Final smoothing: Increased to 12 to reduce turnover and focus on persistent alpha
    return RANK(EMA(raw_signal * regime_gate, 12))