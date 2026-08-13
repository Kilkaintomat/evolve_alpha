from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    prev_close = SHIFT(close, 1)
    open_p = panel['open'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Overnight gap: (Open - PrevClose) / PrevClose
    # Captures overnight news and opening-auction positioning, less noisy than intra-day VWAP
    gap = (open_p - prev_close) / (prev_close + 1e-9)

    # 2. Liquidity conviction: ZSCORE of turnover
    # Normalizing turnover cross-sectionally ensures conviction weight remains robust
    conviction = ZSCORE(turnover)

    # 3. Combine signal and conviction
    # The interaction highlights assets with significant news diffusion in liquid environments
    raw_signal = gap * conviction

    # 4. Smoothing for turnover reduction
    # DECAYLINEAR increases the information horizon, smoothing signal ranks to minimize trading costs
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 5. Final ranking
    # RANK ensures stability and makes the signal suitable for the long-only book requirements
    return RANK(smoothed_signal)