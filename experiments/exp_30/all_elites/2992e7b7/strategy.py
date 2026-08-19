from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA, EMA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for efficient cross-sectional operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].groupby(level='begin').first()

    # Adaptive Parkinson volatility using 10-bar EMA to better capture microstructure regime shifts
    parkinson = EMA((h / (l + 1e-9)), 10)
    
    # Microstructure divergence (VWAP vs Close) with SIGNEDPOWER to dampen outlier dominance
    # This non-linear mapping makes the signal more robust to noisy outliers
    divergence = (vw / (c + 1e-9)) - 1.0
    raw_signal = SIGNEDPOWER(divergence, 0.5) / (parkinson + 1e-6)

    # Macro-Conditioning: FX trend interaction using a faster 30-bar trend signal
    # Captures systemic liquidity shifts relevant to MOEX
    fx_trend = usdrub.rolling(30).mean().pct_change(10).reindex(c.index, axis=0)
    macro_signal = raw_signal.mul(fx_trend, axis=0)

    # Market Neutralization: Residualize against market beta using 120-bar window
    # Shorter window ensures better local market neutrality in shifting regimes
    beta = REGBETA(ret, mkt, 120)
    residual = macro_signal - (beta.shift(1) * mkt)

    # Temporal Smoothing: Reduced window to 30 bars to increase signal recency
    # and improve responsiveness to market microstructure regime changes
    final_signal = DECAYLINEAR(residual, 30)

    return final_signal