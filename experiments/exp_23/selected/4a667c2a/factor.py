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

    # 1. Overnight microstructure gap-alpha: isolate overnight vs intraday mean reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Corwin-Schultz spread proxy: capture microstructure liquidity friction
    # High-low ratios are robust proxies for bid-ask spreads and liquidity constraints
    hl_ratio = high / (low + 1e-9)
    spread_cs = np.log(np.maximum(hl_ratio, 1.0001)).rolling(20).mean()
    spread_signal = -RANK(spread_cs)

    # 3. Residual momentum with path quality filter (20-day window for higher responsiveness)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # R^2 indicates trend stability, filtering out noisy residuals
    momentum = DECAYLINEAR(resid_ret, 20) * RANK(RSQUARE_T(resid_ret, 40))

    # 4. Cross-sectional volatility normalization: dampen idiosyncratic risk
    vol_proxy = resid_ret.rolling(20).std()
    vol_gate = 1.0 / (1.0 + ZSCORE(vol_proxy))

    # 5. Composite signal synthesis
    # Emphasizing momentum and microstructure-driven gaps; spread-signal corrects for illiquidity
    raw_signal = (0.4 * RANK(momentum) + 0.3 * gap_alpha + 0.3 * spread_signal) * vol_gate

    # 6. Final smoothing window to balance persistence and signal decay
    # 12-bar window aligns with observed decay horizon (~11 bars)
    return RANK(DECAYLINEAR(raw_signal, 12))