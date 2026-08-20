from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    rel_ovn_vol = vol / vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE(overnight_ret * rel_ovn_vol)

    # 2. Microstructure Surprise: Use volume-weighted returns relative to history
    # Captures price-volume pressure indicative of institutional accumulation
    amihud = (ret.abs() / (val + 1e-9))
    amihud_surprise = amihud / amihud.rolling(60).mean().fillna(method='ffill')

    # 3. Residual Momentum with enhanced liquidity-beta penalty
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Dynamic rank-based thresholding for liquidity sensitivity, increased multiplier
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.4 * RANK(RANK(liq_beta)))

    # 4. Long-term mean reversion factor
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Lead-lag component: correlation with lagged market return
    lagged_mkt_beta = REGBETA(ret, mkt.shift(1), 60)

    # 6. Dynamic Macro regime modulator
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 30)

    # 7. Smoother Sigmoid Liquidity Gate to avoid clipping
    # Sigmoid function provides a differentiable decay instead of hard cutoff
    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_surprise - 1.0)))

    # 8. Combined Signal construction
    # Prioritize momentum and microstructure surprise; gap signal used for intra-day edge
    raw_signal = (RANK(momentum) * liq_gate) - 0.3 * RANK(amihud_surprise) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev) + 0.1 * RANK(lagged_mkt_beta)

    # 9. Adaptive volatility regime adjustment
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = EMA(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None))

    # 10. Final smoothing to balance reactivity and turnover
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 5))