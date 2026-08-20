from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro Regime Gate: Use binary switch for stability
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    fx_vol = fx_ret.rolling(60).std()
    macro_gate = (fx_vol < fx_vol.rolling(252).median()).astype(float)

    # 2. Microstructure: Gap Alpha
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 3. Residual Momentum & Strengthened Lead-Lag
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    lead_lag = TS_CORR(ret, mkt.shift(1), 20)

    # 4. Liquidity Gate: Amihud conditioning
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))

    # 5. Non-linear Parkinson Volatility Damping: Replaces ZSCORE for stability
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = EMA(parkinson, 20)
    regime_gate = 1.0 / (1.0 + 10.0 * vol_proxy)

    # 6. Combined Alpha: Increased weight on lead-lag micro-information
    raw_signal = (0.3 * RANK(momentum) + 0.3 * gap_alpha + 0.1 * RANK(div_yield) + 0.3 * RANK(lead_lag))
    raw_signal = raw_signal * liq_gate * macro_gate * regime_gate

    # 7. Adaptive smoothing: Faster decay to improve responsiveness
    return RANK(DECAYLINEAR(raw_signal, 8))