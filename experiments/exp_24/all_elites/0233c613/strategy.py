from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_SUM, SIGNEDPOWER, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for computation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    imoex = panel['imoex'].unstack('secid')

    # 1. Overnight and Intraday decomposition
    # Captured via gap and intraday pressure
    gap = (o / c_prev) - 1
    rng = (h - lo).replace(0.0, np.nan).fillna(method='ffill')
    pressure = (((c - lo) - (h - c)) / rng) * v

    # 2. Combined signal with non-linear scaling
    # Emphasize conviction while maintaining signal directionality
    combined = SIGNEDPOWER(pressure + gap, 1.1)

    # 3. Regime Conditioning
    # Condition on 5-bar IMOEX trend to target trending regimes
    market_trend = (imoex / imoex.shift(5)) - 1
    regime_filter = np.sign(market_trend)

    # 4. Volatility Normalization
    # Use 60-day volatility to smooth the denominator vs high-frequency noise
    parkinson_vol = TS_SUM((h/lo).apply(np.log)**2, 60) / (4 * 60 * np.log(2))
    norm_signal = (combined * regime_filter) / (parkinson_vol + 1e-6)

    # 5. Beta-residualization
    # Isolate idiosyncratic alpha components
    beta = REGBETA(panel['ret'].unstack('secid'), mkt, 252)
    alpha = norm_signal * (1 - beta.abs())

    # 6. Smoothing and Ranking
    # 40-day decay is chosen to balance information horizon with turnover costs
    smoothed = DECAYLINEAR(alpha, 40)
    return RANK(smoothed)