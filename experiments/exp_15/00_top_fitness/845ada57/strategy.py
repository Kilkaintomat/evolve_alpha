from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure pressure: (Close-VWAP)/VWAP, normalized for stability
    # ZScore prevents extreme price-VWAP outliers from dominating the factor
    div = (c - vw) / (vw + 1e-12)
    divergence = ZSCORE(div).abs().pow(0.5) * (div > 0).astype(float).replace(0, -1)

    # 2. Risk-Liquidity normalization: Integrate Parkinson volatility, Amihud, and turnover
    # Parkinson vol accounts for intraday range risk; turnover ratio captures institutional scale
    parkinson_vol = (h / (l + 1e-12)).apply(lambda x: x.apply(lambda y: y if y > 0 else 1.0)).apply(lambda x: pd.Series.pow(x, 2)).rolling(20).mean()
    amihud = val / (ret.abs() + 1e-6)
    # Combining liquidity metrics into a dampened risk scalar
    liquidity_risk_scalar = (RANK(amihud) + RANK(turnover)) / (parkinson_vol + 1e-6)

    # 3. Macro-trend conditioning:
    # Using a 60-day trend on USDRUB to identify slow-moving regimes
    macro_trend = usdrub.rolling(60).mean().diff(20).apply(lambda x: (x > 0).astype(float) * 2 - 1)

    # 4. Signal integration and extended DECAYLINEAR smoothing (250-day)
    # Increased window to 250 days to force structural persistence and reduce churning
    raw_signal = divergence * liquidity_risk_scalar * macro_trend
    smoothed_signal = DECAYLINEAR(raw_signal, 250)

    # Final cross-sectional rank scaling
    return RANK(smoothed_signal)