from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market data extraction
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure pressure: (Close-VWAP)/VWAP with signed-sqrt dampening
    div = (c - vw) / (vw + 1e-12)
    divergence = div.abs().pow(0.5) * (div > 0).astype(float).replace(0, -1)

    # 2. Risk-Liquidity normalization: Integrate 60-day Parkinson volatility and beta-residualized liquidity
    # Use 60-day window for stability; beta-residualize liquidity to target idiosyncratic flow
    parkinson_vol = (h / (l + 1e-12)).apply(lambda x: x.apply(lambda y: y if y > 0 else 1.0)).apply(lambda x: pd.Series.pow(x, 2)).rolling(60).mean()
    amihud = val / (ret.abs() + 1e-6)
    beta = REGBETA(amihud, mkt_ret, 60)
    resid_liquidity = amihud - beta.shift(1) * mkt_ret
    liquidity_score = RANK(resid_liquidity) * RANK(tr)
    liquidity_risk_scalar = liquidity_score / (parkinson_vol + 1e-6)

    # 3. Macro-trend conditioning: 60-day trend on USDRUB
    macro_trend = usdrub.rolling(60).mean().diff(20).apply(lambda x: (x > 0).astype(float) * 2 - 1)

    # 4. Signal integration and extended smoothing (250-day DECAYLINEAR)
    # DECAYLINEAR enforces slow, structural persistence; 250 bars is the 'slow' gold standard
    raw_signal = divergence * liquidity_risk_scalar * macro_trend
    smoothed_signal = DECAYLINEAR(raw_signal, 250)

    # Final cross-sectional rank scaling
    return RANK(smoothed_signal)