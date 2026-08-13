from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data components into cross-sectional format
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Parkinson Volatility as a measure of idiosyncratic risk (intraday range)
    # 20-day rolling window provides a consistent noise floor
    log_range = (high / low).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else (y**2) / 4.605))
    parkinson_vol = log_range.rolling(20).mean().pow(0.5)

    # Beta-neutral residual returns focused on idiosyncratic performance
    # Using 250-bar lag for beta ensures no look-ahead risk
    ret = close.pct_change()
    beta = REGBETA(ret, mkt, 250)
    resid = ret - beta.shift(1) * mkt

    # Liquidity-conditioned volume surge
    # Normalizing volume by turnover to isolate relative liquidity health
    liquidity_score = val / (val.rolling(60).mean() + 1e-6)

    # Macro-conditioned factor: USDRUB trend modulates the residual return
    # High trend sensitivity to FX regime shifts stabilizes the book in volatile phases
    usdrub_trend = usdrub.pct_change(10)
    raw_signal = (resid / (parkinson_vol + 1e-6)) * liquidity_score * usdrub_trend

    # Smoothing with 60-day EMA to drastically reduce turnover churn
    # This addresses the high signal-turnover penalty observed in the parent
    smoothed = EMA(raw_signal, 60)

    # Return final cross-sectional rank for stable beta-neutral book construction
    # ZSCORE ensures that the rank distribution is centered for projection
    return RANK(ZSCORE(smoothed))