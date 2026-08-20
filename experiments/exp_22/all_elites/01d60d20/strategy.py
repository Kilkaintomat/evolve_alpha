from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, EMA, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack necessary data fields for cross-sectional operations
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 2. Structural Trend: Measure linearity of price trend over 30 days
    # Using RSQUARE_T captures the 'quality' of the trend rather than magnitude
    trend_signal = RSQUARE_T(c, 30)

    # 3. Liquidity/Volume Conditioning: Isolate high-conviction trends
    # Abnormal volume filters out trends occurring during low-liquidity periods
    v_ema = EMA(v, 60)
    abnormal_vol = v / v_ema.replace(0.0, np.nan)
    
    # 4. Risk Normalization: Dampen high-volatility price action
    # Using rolling 20-day standard deviation to penalize erratic assets
    vol_norm = TS_STD(r, 20)

    # 5. Macro Interaction: Use USDRUB trend to adjust signal propensity
    # A 20-day slope of the FX rate provides a simple macro-regime indicator
    # We use a smoothed sign to adjust the regime effect without excessive noise
    macro_regime = np.sign(EMA(usdrub.diff(20), 10))

    # 6. Composite Alpha Construction
    # Combining structural linearity with volume weight and macro-tilt,
    # normalized by volatility. Rank ensures the final output is cross-sectionally stable.
    raw_signal = (trend_signal * abnormal_vol * macro_regime) / (vol_norm + 1e-9)

    # 7. Final Output: Ranking the cross-section
    # Rank provides the relative performance expectation needed by the book simulator
    return RANK(raw_signal)