from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract unstacked data for cross-sectional processing
    curr_c = panel['adj_close'].unstack('secid')
    curr_h = panel['high'].unstack('secid')
    curr_l = panel['low'].unstack('secid')
    curr_v = panel['value'].unstack('secid')
    curr_ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Amihud liquidity proxy for price impact
    # Measures ruble-volume efficiency; higher impact suggests potential for price drift
    amihud = (abs(curr_ret) / (curr_v + 1e-9)).rolling(20).mean()

    # 2. Parkinson volatility normalization to dampen noisy signals during high-dispersion regimes
    # Uses high-low range to estimate daily noise intensity
    parkinson_vol = (np.log(curr_h / curr_l) ** 2).rolling(20).mean()

    # 3. Macro Trend Tilt: 30-day USDRUB change standardized to capture regime drift
    # Provides exposure to macro-regime sensitive alpha
    usd_delta = usdrub.diff(30) / (usdrub.rolling(60).std() + 1e-9)
    macro_tilt = np.tanh(usd_delta)

    # 4. Construct raw alpha as a liquidity-impact anomaly modulated by macro-regime
    # Inverting liquidity impact as high-impact stocks often mean-revert
    raw_alpha = macro_tilt * (RANK(-1.0 * amihud) / (parkinson_vol + 1e-9))

    # 5. Beta-neutralization to remove market-wide exposure
    # We isolate idiosyncratic skill by subtracting beta-projected market return
    beta = REGBETA(raw_alpha, mkt_ret, 60)
    res_alpha = raw_alpha - beta.shift(1) * mkt_ret

    # 6. Smoothing with DECAYLINEAR to optimize turnover and decay horizon
    # A 60-bar window provides robust autocorrelation suitable for long-only books
    final_alpha = DECAYLINEAR(res_alpha, 60)

    # Continuous cross-sectional ranking
    return RANK(final_alpha)