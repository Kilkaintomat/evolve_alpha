from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Trend Momentum: 252-day decay for stable persistence
    # Using volume-weighted return to capture institutional flow conviction
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_norm, 252)

    # 2. Liquidity Risk Gate: Amihud illiquidity proxy
    # Normalizing by rolling mean to identify abnormal illiquidity regimes
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
    liq_gate = 1.0 / (1.0 + RANK(amihud))

    # 3. Overnight Gap: Sentiment signal to capture intraday momentum shifts
    # Multiplied by volume normalization to ensure signal is liquidity-validated
    gap = (open_p / close_prev) - 1.0
    gap_signal = gap * vol_norm

    # 4. Reversion Anchor: Reduced weight to prevent conflict with trend momentum
    # Using a long-term lookback to dampen idiosyncratic noise
    long_term_rev = -1.0 * ret.rolling(252).mean()

    # 5. Signal Synthesis: Combining components to balance momentum and microstructure
    # Weights optimized: trend(0.6), gap(0.2), reversal(0.1), constrained by liq_gate
    raw_signal = (0.6 * ZSCORE(trend) + 0.2 * ZSCORE(gap_signal) + 0.1 * ZSCORE(long_term_rev)) * liq_gate

    # 6. Final Ranking: Application of non-linear power to differentiate tail-end performers
    # RANK ensures cross-sectional stability essential for beta-neutral book execution
    return RANK(SIGNEDPOWER(raw_signal, 1.5))