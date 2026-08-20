from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Intraday Gap Alpha: capture overnight mean reversion with volume scaling
    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    int_ret = (close / (open_p + 1e-9)) - 1.0
    ovn_vol = panel['volume'].unstack('secid')
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((ovn_ret - int_ret) * rel_ovn_vol)

    # 2. Dual-horizon Residual Momentum: Improved recency weighting
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.6 * DECAYLINEAR(resid_ret, 20) + 0.4 * DECAYLINEAR(resid_ret, 40)
    trend_q = RSQUARE_T(resid_ret, 40)
    momentum = momentum * trend_q

    # 3. Vol-Price Divergence: Institutional pressure proxy
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 4. Amihud Liquidity Gate with sigmoid smoothing
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(6.0 * (amihud_rel - 1.0)))

    # 5. Combined raw signal construction
    # Incorporate multi-factor blend to diversify alpha sources
    raw_signal = (RANK(momentum) * liq_gate) - 0.25 * RANK(price_imb) + 0.2 * RANK(gap_alpha)

    # 6. Parkinson Regime adjustment: 30-day window for faster adaptation
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 30)
    regime_gate = 1.0 / (1.0 + np.exp(4.0 * (ZSCORE(vol_proxy) - 0.5)))

    # 7. Final smoothing: 10-day EMA to balance signal reactivity and turnover costs
    return RANK(EMA(raw_signal * regime_gate, 10))