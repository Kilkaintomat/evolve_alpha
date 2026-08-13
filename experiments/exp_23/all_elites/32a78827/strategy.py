from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, TS_STD, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core components for microstructure analysis
    price = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # Calculate VWAP-relative pressure: (Close / VWAP) - 1
    # Captures intraday exhaustion or momentum relative to the volume-weighted cost basis
    vwap_pressure = (price / vwap) - 1.0
    
    # Normalize by 20-day rolling volatility to dampen signals during unstable market periods
    # This addresses excessive drawdown by reducing conviction when price is noisy
    vol_norm = vwap_pressure / (TS_STD(ret, 20) + 1e-9)
    
    # Calculate liquidity-weighted turnover intensity
    # Prioritizes stocks showing stronger volume-price interaction
    adv60 = TS_MEAN(val, 60)
    liq_factor = val / (adv60 + 1e-9)
    
    # Combine the microstructure signal with liquidity intensity
    # Using rank-based interaction to ensure robustness against cross-sectional outliers
    raw_signal = RANK(vol_norm) * RANK(liq_factor)
    
    # Macro-regime conditioning: multiply by the sign of the 20-day brent trend
    # Aligns the signal with the broader macro environment to improve regime robustness
    brent_trend = brent - SHIFT(brent, 20)
    macro_multiplier = (brent_trend > 0).astype(float) * 2 - 1
    
    # Smooth with EMA(40) to reduce signal turnover and enhance rank persistence
    # A longer horizon (40) is used to lower churn compared to initial 10-bar decays
    smoothed = EMA(raw_signal * macro_multiplier, 40)
    
    # Final cross-sectional normalization to ensure the factor is ready for ranking
    return ZSCORE(smoothed)