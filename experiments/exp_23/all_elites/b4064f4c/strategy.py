from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Improved Gap Alpha: relative overnight volume scaling
    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    int_ret = (close / (open_p + 1e-9)) - 1.0
    ovn_vol = panel['volume'].unstack('secid')
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((ovn_ret - int_ret) * rel_ovn_vol)

    # 2. Residual Momentum with path-quality filter and cross-sectional lead-lag
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Shortened lead-lag window to 10 days to match information half-life
    lead_lag = REGBETA(resid_ret, mkt.shift(1), 10)
    trend_q = RSQUARE_T(resid_ret, 60)
    momentum = DECAYLINEAR(resid_ret, 60) * trend_q * (1.0 + RANK(lead_lag))

    # 3. Intraday Momentum to decouple from slow residual momentum
    intra_ret = close / (open_p + 1e-9) - 1.0
    intra_mom = DECAYLINEAR(intra_ret, 5)

    # 4. Microstructure cost: spread proxy normalized by liquidity
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(21).median() + 1e-6)

    # 5. Macro regime modulator: Dampen during FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 100)

    # 6. Softened Amihud Liquidity Gate
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))

    # 7. Combined signal construction
    raw_signal = (RANK(momentum) * liq_gate * regime_mod) + 0.2 * RANK(intra_mom) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha

    # 8. Parkinson Regime adjustment using sigmoid for smooth transition
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 60)
    # Logistic gating instead of hard clip to preserve signal continuity
    regime_gate = 1.0 / (1.0 + np.exp(5.0 * (ZSCORE(vol_proxy) - 0.5)))

    # 9. Final smoothing: 12-day EMA window to improve recency-weighted fitness
    return RANK(EMA(raw_signal * regime_gate, 12))