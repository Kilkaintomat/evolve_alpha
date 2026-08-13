from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, RANK, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Decomposition: Overnight gap vs Intraday performance
    # Overnight gap captures institutional sentiment; intraday return captures microstructure flow
    gap = (open_p / close_prev) - 1
    intraday = (close / open_p) - 1

    # 2. Flow analysis: Price-volume divergence proxy
    # Measures if intraday returns are supported by volume
    flow = intraday * RANK(vol)

    # 3. Volatility Normalization: 5-day Parkinson for intraday regime shifts
    # Captures current volatility regimes more effectively than 20-day windows
    log_range = (np.log(hi / lo).clip(lower=1e-6)**2) / (4 * np.log(2))
    vol_parkinson = log_range.rolling(5).mean().pow(0.5)

    # 4. Hybrid Signal Construction
    # Combines overnight gap and intraday flow, scaled by short-term idiosyncratic volatility
    raw_signal = (gap + SIGNEDPOWER(flow, 0.5)) / (vol_parkinson + 1e-9)

    # 5. Dynamic smoothing: 10-day DECAYLINEAR to improve responsiveness
    # Reduced window captures alpha decays faster and lowers signal turnover
    smoothed = DECAYLINEAR(raw_signal, 10)

    # 6. Final Ranking
    # ZSCORE ensures stable distribution for the beta-neutral projection harness
    return ZSCORE(smoothed)