from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; using adjusted prices for momentum
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Parkinson Volatility: Measure idiosyncratic intraday range as a stabilizer
    # Parkinson captures range risk more robustly than flat standard deviation
    park = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
    vol_damp = EMA(park, 21).replace(0, np.nan)

    # 2. Risk-adjusted Momentum: Normalize momentum velocity by Parkinson volatility
    # This focuses the signal on steady price moves rather than high-volatility noise
    mom = (c / c.shift(21)) - 1.0
    risk_adj_mom = ZSCORE(mom / (vol_damp + 1e-9))

    # 3. Microstructure: Capture overnight gap and intraday reversal efficiency
    # ZSCORE prevents outliers from dominating individual components
    gap = ZSCORE((o / c.shift(1)) - 1.0)
    irrev = ZSCORE(-((c / o) - 1.0))

    # 4. Liquidity: Relative volume surge detection
    # Log volume ratio against 60-day EMA to identify liquidity shifts
    log_vol = np.log1p(v)
    rel_vol = ZSCORE(log_vol / EMA(log_vol, 60))

    # 5. Composite Alpha: Additive combination of normalized signals
    raw_signal = risk_adj_mom + gap + irrev + rel_vol

    # 6. Temporal Smoothing: Apply aggressive decay window to minimize turnover
    # A 100-bar window acts as a low-pass filter on the signal rank, improving consistency
    return DECAYLINEAR(raw_signal, 100)