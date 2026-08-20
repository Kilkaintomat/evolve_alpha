from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, SHIFT, ZSCORE, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for vectorization
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close_lag = SHIFT(close, 1)

    # 1. Residual Momentum: Subtract beta-adjusted market return to focus on stock-specific diffusion
    ret = (close / close_lag) - 1
    beta = REGBETA(ret, mkt_ret, 252)
    res_momentum = ret - (SHIFT(beta, 1) * mkt_ret)
    momentum_score = ZSCORE(EMA(res_momentum, 60)) # Smooth to capture long-term diffusion

    # 2. Liquidity-Aware Price Pressure: Close vs VWAP interaction smoothed
    # Capture liquidity exhaustion as a mean-reversion signal
    price_pressure = ZSCORE(EMA((close - vwap) / (vwap + 1e-9), 20))

    # 3. Persistent Overnight Gap: 5-day window to reduce sensitivity to 1-day noise
    gap = ZSCORE(EMA((open_p / close_lag) - 1, 5))

    # 4. Abnormal Relative Volume: ZSCORE-normalized volume intensity
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = ZSCORE(vol / (avg_vol + 1e-9))

    # 5. Additive Composite: Weights adjusted to balance components without nullifying signals
    # Additive approach allows signals to contribute independently
    raw_signal = (0.3 * momentum_score) + (0.3 * price_pressure) + (0.2 * gap) + (0.2 * abnormal_vol)

    # 6. Apply heavy smoothing to keep signal turnover low (target < 10x)
    smoothed = EMA(raw_signal, span=60)
    
    # 7. Final cross-sectional normalization for ranking stability
    return ZSCORE(smoothed)