from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting base inputs for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Parkinson vol for robust idiosyncratic risk normalization
    # Parkinson captures intraday range effectively as a proxy for volatility
    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)

    # 2. Risk-adjusted Momentum component
    # Normalize return velocity by volatility to focus on consistent trend quality
    ret = (c / c.shift(1)) - 1.0
    mom = (c / c.shift(21) - 1.0)
    risk_adj_mom = mom / (TS_STD(ret, 20).replace(0, np.nan) + 1e-9)
    trend_quality = RANK(risk_adj_mom) / (vol_dampener + 1e-9)

    # 3. Sentiment: Separate overnight gaps from intraday reversal to capture microstructure
    gap = RANK((o / prev_c) - 1.0)
    intraday_rev = -RANK((c / o) - 1.0)

    # 4. Volume conviction: EMA-smoothed log volume ratio
    log_vol = np.log1p(v)
    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)

    # 5. Composite Signal: Combined factors with rank-based constraints
    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)

    # 6. Final smoothing: Increased decay window to 45 to reduce churn and turnover costs
    # Use a longer window to ensure signal alpha persists beyond the t+1->t+2 trade execution
    return RANK(DECAYLINEAR(raw_signal, 45))