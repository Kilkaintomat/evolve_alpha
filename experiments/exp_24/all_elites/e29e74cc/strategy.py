from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity: Corwin-Schultz spread proxy interacted with Amihud illiquidity
    beta_cs = (np.log(high/low)**2).rolling(5).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    amihud = (ret.abs() / (val + 1e-9))
    liquidity_factor = RANK(-spread * (1.0 + RANK(amihud)))

    # 4. Regime Filter: Binary trend indicator instead of rigid ratio
    # Using direction of market momentum to filter signal magnitude
    mkt_trend = mkt_ret.rolling(60).mean()
    regime_mask = (mkt_trend > 0).astype(float) * 2.0 - 1.0

    # 5. Signal Synthesis: Combined trend, gap, and liquidity components
    raw_signal = (0.35 * trend_consistency + 0.3 * overnight_gap + 0.35 * liquidity_factor)

    # 6. Recursive Smoothing: Extended windows to 504 and 756 to reduce churn
    # This aligns the internal horizon with the primary fitness recency weight
    decayed = 0.5 * DECAYLINEAR(raw_signal, 504) + 0.5 * DECAYLINEAR(raw_signal, 756)
    smoothed_signal = EMA(decayed, 252) * regime_mask

    # 7. Final Tail-Risk Management: Volatility normalization
    # Protects against holding high-volatility, low-liquidity stocks
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = smoothed_signal / std_adj

    # Cross-sectional rank return for long-only book participation
    return RANK(final_signal)