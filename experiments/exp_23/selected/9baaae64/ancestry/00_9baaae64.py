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

    # 1. Macro Regime Gate: Soft non-linear scaling of signal via FX volatility
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    fx_vol = fx_ret.rolling(60).std()
    macro_gate = 1.0 / (1.0 + 2.0 * np.tanh(fx_vol * 10.0))

    # 2. Microstructure: Gap Alpha captures overnight vs intraday information
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 3. Residual Momentum & Lead-Lag mechanism
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    lead_lag = TS_CORR(ret, mkt.shift(1), 20)

    # 4. Liquidity Gate
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))

    # 5. Volatility Damping
    range_vol = (high - low) / (close + 1e-9)
    vol_proxy = range_vol.rolling(60).mean()
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 6. Combined Alpha Construction: Weighted momentum, gap, and dividend conditioning
    # Inclusion of dividend yield as a value-based conditioning mechanism
    raw_signal = (0.4 * RANK(momentum) + 0.3 * gap_alpha + 0.2 * RANK(div_yield) + 0.1 * RANK(lead_lag)) 
    raw_signal = raw_signal * liq_gate * macro_gate * regime_gate

    # 7. Adaptive smoothing: Faster decay to improve responsiveness and decrease autocorrelation
    return RANK(DECAYLINEAR(raw_signal, 12))