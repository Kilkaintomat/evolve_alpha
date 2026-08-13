from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic risk isolation: 252-day window for stability
    # Captured as stock-specific residual return, removing market-wide beta sensitivity
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure liquidity: rank-normalized Corwin-Schultz spread
    # Rank normalization prevents outliers in volatility from dominating the cross-section
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = RANK(hl_ratio.rolling(60).mean())

    # 3. Dynamic liquidity risk: Amihud ratio interacting with median turnover
    # Punishes illiquid assets where price formation is unreliable
    amihud = (ret.abs() / (value + 1e-9))
    tr_med = tr.rolling(60).median() + 1e-9
    liq_penalty = RANK(amihud / (tr_med + 1e-9))

    # 4. Path quality gate: RSQUARE_T persistence filter
    # Normalizing by Parkinson range vol suppresses erratic, noisy price behavior
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 90) / (parkinson + 1e-9)

    # 5. Sigmoidal regime filter: dampens signal during extreme market noise
    # Tanh bounds the mask between -1 and 1, preventing extreme signal saturation
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_std = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(mkt_ema_fast / mkt_std)

    # 6. Signal synthesis: blending components with high-decay windows
    # Use 252 for core signals to force lower annual turnover and increase signal horizon
    raw_signal = (-0.3 * cs_spread + 0.3 * RANK(trend_consistency) + 0.4 * RANK(idiosyncratic_ret) - 0.2 * liq_penalty)
    smoothed_signal = DECAYLINEAR(raw_signal, 252)

    # Apply regime mask and return rank
    # Final cross-sectional ordering provides the alpha signal
    return RANK(smoothed_signal * regime_mask)