from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure and macro-regime analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Overnight Gap with non-linear amplification
    # SIGNEDPOWER amplifies tail events, better capturing structural reversal potential
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    gap_ranked = SIGNEDPOWER(RANK(gap), 2.0)

    # 2. Abnormal volume to condition liquidity and institutional conviction
    # Normalizing against 60-day mean reduces sensitivity to transients
    adv60 = TS_MEAN(volume, 60)
    abn_vol = volume / (adv60 + 1e-9)

    # 3. Micro-friction: VWAP divergence as a mean-reversion trigger
    # Using RANK instead of raw values dampens impact of extreme outliers
    vwap_divergence = RANK((close / (vwap + 1e-9)) - 1.0)

    # 4. Construct persistent signals with 180-bar decay
    # Longer horizon captures slower trends, reducing churn and improving turnover budget
    gap_conviction = CORR(gap_ranked, RANK(abn_vol), 60)
    combined_signal = DECAYLINEAR(gap_conviction, 180) - 0.5 * DECAYLINEAR(vwap_divergence, 180)

    # 5. Final cross-sectional ranking to ensure market neutrality and stability
    # RANK is robust to distribution shifts compared to ZSCORE
    return RANK(combined_signal)