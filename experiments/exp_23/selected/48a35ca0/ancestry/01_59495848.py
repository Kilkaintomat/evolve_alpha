from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro Regime Gate: Adjust signal intensity based on currency volatility
    # Using a 60-day rolling volatility to identify unstable regimes
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    fx_vol = fx_ret.rolling(60).std()
    macro_gate = 1.0 / (1.0 + 5.0 * fx_vol)

    # 2. Microstructure: Gap Alpha captures overnight vs intraday information diffusion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 3. Residual Momentum: Trend intensity with 40-bar decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)

    # 4. Soft Liquidity Gate: Amihud-based filter, softened intensity
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))

    # 5. Volatility Damping: Use a robust range-based volatility proxy instead of Parkinson
    range_vol = (high - low) / (close + 1e-9)
    vol_proxy = range_vol.rolling(120).mean()
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy))

    # 6. Combined Alpha Construction: Weighted momentum and gap alpha modulated by gates
    raw_signal = (RANK(momentum) * liq_gate * macro_gate) + (0.3 * gap_alpha)

    # 7. Adaptive smoothing: Increased window to 40 bars to lower turnover
    # This balances stability with responsiveness while significantly reducing turnover regularizer impact
    return RANK(EMA(raw_signal * regime_gate, 40))