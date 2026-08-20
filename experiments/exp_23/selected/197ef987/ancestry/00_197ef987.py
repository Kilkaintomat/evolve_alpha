from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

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

    # 2. Microstructure cost proxy: spread range normalized by median turnover
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)

    # 3. Residual momentum with R^2-based path quality filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum_base = DECAYLINEAR(resid_ret, 60)
    trend_quality = RSQUARE_T(resid_ret, 60)
    momentum = momentum_base * RANK(trend_quality)

    # 4. Volume-Price correlation: capture liquidity-driven price pressure
    vp_corr = CORR(ret, val, 20)

    # 5. Macro-regime adjustment for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 6. Amihud liquidity gate with softened intensity to improve coverage
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))

    # 7. Combined signal: blend momentum, gap, liquidity-pressure, and micro-costs
    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.2 * RANK(vp_corr)

    # 8. Adaptive Parkinson Regime gate: scaled with turnover activity to dampen in stress
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    vol_regime = vol_proxy * RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_regime).clip(0, None))

    # 9. 15-bar smoothing balances persistence and turnover requirements
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 15))