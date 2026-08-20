from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA, DECAYLINEAR, TS_CORR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy as a liquidity premium
    # Captured by high/low ratios over 20 days
    spread_proxy = (np.log(high / (low + 1e-9))).rolling(20).mean()

    # 2. Mean Reversion: Overnight vs Intraday mismatch
    overnight = (open_p / close.shift(1)) - 1.0
    intraday = (close / open_p) - 1.0
    gap_mismatch = np.sign(overnight) * -np.sign(intraday)

    # 3. Regime Filter: Brent trend to scale signals during market stress
    # 60-day trend of oil as a proxy for commodity/macro regime shifts
    brent_trend = (brent / brent.shift(60)) - 1.0
    regime_filter = np.sign(brent_trend)

    # 4. Synthesis: Combine spreads, gap signals, and regime modulation
    # Use 120-day DECAYLINEAR for persistence and stability
    conviction = TS_CORR(intraday, vol, 60)
    raw_signal = (gap_mismatch * conviction + RANK(spread_proxy) * 0.5) * regime_filter
    signal = DECAYLINEAR(raw_signal, 120)

    # 5. Volatility Scaling: Inverse return std as risk-targeting dampener
    # Use 60-day window for stability
    v_penalty = 1.0 / (TS_STD(ret, 60) + 1e-9)
    final_alpha = signal * v_penalty

    # 6. Beta-neutralization: EWMA-weighted regression window (90-day decay)
    beta = REGBETA(ret, mkt, 90)
    neutral_alpha = final_alpha - (beta.shift(1) * mkt)

    # Final cross-sectional output with 60-day EMA smoothing to reduce turnover
    return RANK(EMA(neutral_alpha, 60))