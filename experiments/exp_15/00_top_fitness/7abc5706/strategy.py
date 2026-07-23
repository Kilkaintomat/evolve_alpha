from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market data extraction
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure pressure: (Close-VWAP)/VWAP with signed-sqrt dampening
    div = (c - vw) / (vw + 1e-12)
    divergence = div.abs().pow(0.5) * (div > 0).astype(float).replace(0, -1)

    # 2. Risk-Liquidity normalization: Integrate Parkinson volatility, Amihud, and Turnover
    # Using 20-day Parkinson volatility to normalize risk; added turnover ratio to differentiate liquidity
    parkinson_vol = (h / (l + 1e-12)).apply(lambda x: x.apply(lambda y: y if y > 0 else 1.0)).apply(lambda x: pd.Series.pow(x, 2)).rolling(20).mean()
    amihud = val / (ret.abs() + 1e-6)
    # Combine Amihud and turnover ratio for a more robust liquidity measure
    liquidity_score = RANK(amihud) * RANK(tr)
    liquidity_risk_scalar = liquidity_score / (parkinson_vol + 1e-6)

    # 3. Macro-trend conditioning: 60-day trend on USDRUB
    # Captures broad FX regime shifts impacting local equity risk appetite
    macro_trend = usdrub.rolling(60).mean().diff(20).apply(lambda x: (x > 0).astype(float) * 2 - 1)

    # 4. Signal integration and extended smoothing (200-day EMA)
    # Increased smoothing window to 200 days to strictly enforce slow, persistent signal behavior
    raw_signal = divergence * liquidity_risk_scalar * macro_trend
    smoothed_signal = EMA(raw_signal, 200)

    # Final cross-sectional rank scaling
    # Ensures uniform ranking for the long-only strategy
    return RANK(smoothed_signal)