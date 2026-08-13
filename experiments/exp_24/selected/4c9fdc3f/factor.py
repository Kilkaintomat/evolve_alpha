from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input fields for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Amihud liquidity proxy for price impact
    # Measures ruble-volume efficiency; higher impact suggests potential for price drift
    amihud = (ret.abs() / (v + 1e-9)).rolling(20).mean()

    # 2. Parkinson volatility normalization to dampen noisy signals
    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2).rolling(20).mean()

    # 3. Macro Trend Tilt: 30-day USDRUB change standardized
    # Captured via tanh to provide a regime pivot without extreme outlier effects
    usd_delta = (usdrub.diff(30) / (usdrub.rolling(60).std() + 1e-9))
    macro_tilt = np.tanh(usd_delta)

    # 4. Lead-lag mechanism: correlate stock returns with lagged market returns
    # Captures frictions where stocks react to yesterday's market move
    lead_lag = CORR(ret, mkt.shift(1), 20)

    # 5. Construct raw alpha as a liquidity-impact anomaly
    # Modulated by macro-regime and lead-lag, risk-adjusted by Parkinson volatility
    raw_alpha = macro_tilt * (RANK(-1.0 * amihud) + RANK(lead_lag)) / (parkinson_vol + 1e-9)

    # 6. Volatility scaling to protect against drawdown during market spikes
    # Dampens signals in stocks with high realized volatility
    vol_scaling = 1.0 / (TS_STD(ret, 20) + 1e-9)
    scaled_alpha = raw_alpha * vol_scaling

    # 7. Beta-neutralization to remove market-wide exposure
    # Isolate idiosyncratic skill by subtracting beta-projected market return
    beta = REGBETA(scaled_alpha, mkt, 60)
    res_alpha = scaled_alpha - beta.shift(1) * mkt

    # 8. Smoothing with DECAYLINEAR to optimize signal decay horizon
    # A 60-bar window stabilizes position holding times
    final_alpha = DECAYLINEAR(res_alpha, 60)

    # Continuous cross-sectional ranking
    return RANK(final_alpha)