from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for consistent cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 3. Microstructure Friction: Corwin-Schultz spread proxy (2-day high/low ratio)
    # Captures bid-ask spread information more accurately than simple volume
    hl_ratio = (np.log(high / low + 1e-6))**2
    cs_spread = (hl_ratio + hl_ratio.shift(1)) / 2.0
    
    # 4. Parkinson Volatility: Measure of intraday dispersion
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
    
    # 5. Composite signal: Multiplicative interaction between momentum, gap, and liquidity friction
    # Z-scoring components ensures no single outlier dominates the composite ranking
    norm_resid = ZSCORE(resid_ret) + ZSCORE(gap) - 0.5 * ZSCORE(cs_spread)
    raw_signal = norm_resid * range_inv

    # 6. Regime-Modulation: Bias signal by USDRUB trend, normalized by FX volatility
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))

    # 7. Smoothing: Use a 40-day window to balance turnover and signal persistence
    smoothed_signal = DECAYLINEAR(regime_modulated, 40)
    
    # 8. Volatility Normalization: Final stage to mitigate drawdown inconsistency
    final_signal = smoothed_signal / (TS_STD(smoothed_signal, 20) + 1e-9)
    
    # Normalize cross-sectionally for stable ranking input
    return ZSCORE(final_signal)