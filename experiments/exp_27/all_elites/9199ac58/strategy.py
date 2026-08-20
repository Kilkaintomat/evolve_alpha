from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Institutional Efficiency: Close vs VWAP discrepancy
    # Captured as a mean-reversion signal using a 20-bar decay to prioritize current execution pressure.
    vwap_dev = DECAYLINEAR(close / vwap - 1, 20)

    # 2. Liquidity penalty: Amihud proxy
    # Penalizes names with high return-to-turnover ratio, favoring cost-efficient execution.
    amihud = np.abs(ret) / (value + 1e-6)
    liquidity_score = 1 / (amihud.rolling(20).mean() + 1e-6)

    # 3. Regime Conditioning: USDRUB Trend
    # Replaces noisy rolling correlation with a regime-conditional trend filter for macro sensitivity.
    usdrub_trend = (usdrub / SHIFT(usdrub, 20)) - 1
    regime_tilt = np.sign(usdrub_trend)

    # 4. Composite Signal Construction
    # Combine efficiency, liquidity, and macro tilt to capture stable institutional alpha.
    raw_signal = vwap_dev * liquidity_score * regime_tilt

    # 5. Smoothing and Outlier Management
    # Use a 60-bar decay for persistence and ZSCORE clipping to maintain cross-sectional stability.
    smoothed = DECAYLINEAR(raw_signal, 60)
    z_signal = ZSCORE(smoothed.clip(-2.5, 2.5))

    # Final cross-sectional ranking centered for beta-neutral projection robustness
    return RANK(z_signal)