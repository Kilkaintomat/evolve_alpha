from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, context, and volume data
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Decay-weighted Amihud for liquidity shocks
    amihud = abs(ret) / (turnover + 1e-9)
    amihud_decay = DECAYLINEAR(amihud, 60)

    # 2. Volatility-adjusted microstructure signal
    # Normalize by trailing volatility (TS_STD) to dampen outlier shocks
    vol_norm = TS_STD(ret, 20)
    liq_risk = ZSCORE(amihud_decay) / (ZSCORE(vol_norm) + 1e-9)

    # 3. Macro-Conditioned Tilt: 60-day trend of USDRUB
    # Use tanh to non-linearly dampen the regime intensity for stability
    usdrub_ema = EMA(usdrub, 60)
    macro_trend = np.tanh((usdrub / usdrub_ema) - 1.0)

    # 4. Integrated Alpha
    # Apply tanh to the liquidity risk factor to bind values and prevent outliers
    final_signal = np.tanh(liq_risk) * macro_trend

    # 5. Final cross-sectional ranking
    # RANK ensures robustness across market regimes
    return RANK(final_signal)