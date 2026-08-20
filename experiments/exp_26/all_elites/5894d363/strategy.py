from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_MEAN, ZSCORE, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close to avoid distortions from corporate actions
    adj_close = panel['adj_close'].unstack('secid')
    low = panel['low'].unstack('secid')
    high = panel['high'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Multi-window momentum blend: 20-day (fast) and 126-day (slow) to capture distinct diffusion speeds
    mom_20 = adj_close / adj_close.shift(20) - 1
    mom_126 = adj_close / adj_close.shift(126) - 1
    momentum = 0.4 * mom_20 + 0.6 * mom_126

    # Microstructure: Corwin-Schultz spread proxy (high/low range ratio) to gauge liquidity risk
    # This filters out names with high transaction costs that penalize the T+1 book fill
    spread = (np.log(high / low)**2) / (4 * np.log(2))
    liquidity_filter = 1 / (1 + EMA(spread, span=20))

    # Short-term reversal component based on T+1 liquidity mean-reversion
    # Exploits the tendency for extreme 1-day moves to partially reverse
    reversal = -ret

    # Combine signals: momentum, liquidity-risk modulation, and reversal
    # Additive structure avoids the instability of the multiplicative Brent-trend model
    raw_signal = (momentum * liquidity_filter) + (0.3 * reversal * liquidity_filter)

    # Apply EMA smoothing to enforce signal persistence and reduce turnover regularizer penalty
    # The span of 20 days aligns with the momentum-driven signal decay
    smoothed = EMA(raw_signal, span=20)

    # Return ZSCORE to ensure cross-sectional neutrality for the beta-neutral book
    return ZSCORE(smoothed)