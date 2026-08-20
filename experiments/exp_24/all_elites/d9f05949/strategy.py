from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # ZSCORE keeps the distribution stable for cross-sectional ranks
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Using longer rolling windows to avoid noise from daily idiosyncratic spikes
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity-Price interaction: Non-linear mean reversion signal
    # (VWAP - Close) * (Normalized Volume) captures execution-driven price pressure
    adv = vol.rolling(60).mean()
    vol_norm = vol / (adv + 1e-9)
    liquidity_signal = RANK((vwap - c) * vol_norm)

    # 4. Regime Filter: Momentum-based equity regime mask
    # Aligns signal sign with the broader equity market momentum rather than macro rates
    mkt_mom = mkt_ret.rolling(120).mean()
    regime_mask = np.sign(mkt_mom)

    # 5. Signal Synthesis
    # Combining microstructure, trend quality, and execution pressure
    raw_signal = (0.35 * trend_consistency + 0.3 * overnight_gap + 0.35 * liquidity_signal)

    # 6. Recursive Smoothing
    # Increased windows to reduce signal churn and improve turnover metrics
    decayed = 0.5 * DECAYLINEAR(raw_signal, 252) + 0.5 * DECAYLINEAR(raw_signal, 504)
    smoothed_signal = EMA(decayed, 126) * regime_mask

    # 7. Final Tail-Risk Management: Volatility normalization
    # Parkinson range is more stable than return standard deviation
    vol_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / vol_adj

    # Rank the final signal cross-sectionally for long-only book submission
    return RANK(final_signal)