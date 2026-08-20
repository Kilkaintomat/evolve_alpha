from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure analysis
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Microstructure gauge: range normalized by turnover volume
    # High range relative to low turnover often indicates information-asymmetry or liquidity stress
    range_val = (h - l) / (c + 1e-6)
    micro_signal = range_val / (vol.rolling(20).mean() + 1e-6)

    # Macro regime conditioning: trend of USDRUB
    # We use a long-horizon EMA to identify currency regime (depreciation vs appreciation)
    usdrub_trend = (usdrub / EMA(usdrub, 120)) - 1
    usdrub_sign = usdrub_trend.apply(lambda x: x.apply(lambda y: 1 if y > 0 else -1))

    # Combine microstructure signal with macro conditioning
    # The signal is conditioned to flip sign depending on the FX trend
    # This targets regime-specific anomalies not captured by pure price-momentum
    raw_signal = micro_signal * usdrub_sign

    # Volatility normalization to reduce impact of outliers in high-vol regime
    # Using ZSCORE across names per bar ensures consistent positioning
    # Smoothing with 60-bar EMA reduces turnover, aligning with the T+1 execution lag
    smoothed = EMA(raw_signal, 60)
    return ZSCORE(smoothed)