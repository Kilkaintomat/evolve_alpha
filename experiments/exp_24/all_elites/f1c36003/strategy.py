from __future__ import annotations
import pandas as pd
from helper import TS_STD, EMA, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking required data fields for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid') # Contextual macro variable

    # 1. Price-Volume Divergence: Close vs VWAP conditioned by relative volume
    # High volume deviations indicate potential microstructure imbalances
    vol_norm = v / TS_MEAN(v, 60)
    divergence = (c / vwap - 1.0) * vol_norm

    # 2. Volatility Normalization: scale by recent return volatility to dampen signal during noisy regimes
    # This addresses poor Martin ratio performance in the parent
    vol_scale = TS_STD(ret, 20)
    norm_signal = divergence / (vol_scale + 1e-12)

    # 3. Macro conditioning: Multiplier based on the medium-term trend of USDRUB
    # FX-trend sign informs the expected direction of market stress/liquidity
    fx_trend = EMA(fx, 60) - EMA(fx, 20)
    alpha = norm_signal * (1.0 + fx_trend)

    # 4. Smoothing: EMA ensures the signal is robust and reduces turnover costs
    # A 5-day EMA provides faster response than the original 12-21 day windows
    return EMA(alpha, 5)