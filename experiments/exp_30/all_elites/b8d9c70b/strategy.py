from __future__ import annotations
import pandas as pd
from helper import SHIFT, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Beta-neutral residualization: isolate idiosyncratic return
    # Removes market exposure to focus on stock-specific reversal
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Institutional pressure: VWAP-Close divergence weighted by relative volume
    # Relative volume (vol/median) filters out low-volume noise in the pressure signal
    rel_vol = vol / vol.rolling(60).median()
    pressure = ((c / v) - 1) * rel_vol

    # 3. Overnight vs Intraday components
    overnight_ret = (o / SHIFT(c, 1)) - 1
    intraday_ret = (c / o) - 1

    # 4. Combine into multi-factor alpha
    # Use residual returns to capture mean-reversion in specific name performance
    raw_alpha = -(overnight_ret + intraday_ret + pressure + resid_ret)

    # 5. Parkinson range volatility normalization
    # Dampens signal in high-volatility regimes; use 60 bars for a more stable estimate
    parkinson_vol = (h / l).rolling(60).mean()
    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)

    # 6. Low-pass filter for persistence
    # 120-bar decay window to significantly reduce signal turnover
    smoothed_alpha = DECAYLINEAR(scaled_alpha, 120)

    # 7. Final cross-sectional ZSCORE to produce the ranking
    return ZSCORE(smoothed_alpha)