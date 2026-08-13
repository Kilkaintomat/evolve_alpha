from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format (time x secid)
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Liquidity-weighting the microstructure pressure component;
    # Use turnover ratio (v / median_v) to weight by conviction.
    # Adding 1e-9 to avoid division by zero in illiquid periods.
    adv60 = TS_MEAN(v, 60)
    liq_conviction = v / (adv60 + 1e-9)
    pressure = (c / vwap - 1.0) * liq_conviction

    # Macro-conditioning to flip signal sign based on USDRUB 20-day momentum;
    # This helps capture regime-dependent microstructure behaviors.
    macro_trend = (usdrub / usdrub.shift(20)) - 1.0
    macro_tilt = (macro_trend > 0).astype(int) * 2 - 1

    # Combine into a raw signal and smooth to reduce churn.
    # Smoothing improves autocorrelation and reduces annual turnover.
    raw_signal = pressure * macro_tilt
    smooth_signal = DECAYLINEAR(raw_signal, 20)

    # Final cross-sectional normalization to facilitate ranking.
    return ZSCORE(smooth_signal)