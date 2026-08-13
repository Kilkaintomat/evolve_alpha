from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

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

    # 1. Component Alpha: Overnight vs Intraday Gap
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Institutional pressure: Price-VWAP imbalance
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Microstructure: Normalized spread proxy
    # Scales spread by median volume to penalize illiquidity relative to trading activity
    raw_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = raw_spread / (val.rolling(20).median() + 1e-6)

    # 4. Residual Momentum: 60-day trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 5. Adaptive Liquidity Gate: Responsive 60-day quantile
    # Replaces static thresholds with dynamic adaptation to local liquidity regimes
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_threshold = amihud_rel.rolling(60).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))

    # 6. Combined signal construction: Balancing alpha with microstructure and liquidity
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * RANK(gap_alpha) - 0.2 * RANK(price_imb)

    # 7. Non-linear Parkinson Regime gate: Dampens signal in unstable volatility regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    # Sigmoid function for stable regime attenuation instead of ZSCORE clipping
    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (ZSCORE(vol_proxy) - 0.5)))

    # 8. Final scaling: EMA to balance reactivity with low turnover requirements
    return RANK(EMA(raw_signal * regime_gate, 5))