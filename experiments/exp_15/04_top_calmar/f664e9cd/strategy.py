from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure pressure: Close vs VWAP
    # Captured as (Close-VWAP)/VWAP, using signed-sqrt to handle intensity
    div = (c - vw) / (vw + 1e-12)
    divergence = div.abs().pow(0.5) * (div > 0).astype(float).replace(0, -1)

    # 2. Liquidity & Risk: Corwin-Schultz spread proxy + Beta-residualized turnover
    # Using a 2-day high/low ratio proxy for spread as a liquidity cost measure
    spread_proxy = (h / l).rolling(2).max().apply(lambda x: x.apply(lambda y: 2 * (y**0.5 - 1)))
    
    # Beta-neutralizing turnover to focus on idiosyncratic institutional flow
    beta_tr = REGBETA(tr, mkt_ret, 60)
    resid_tr = tr - beta_tr.shift(1) * mkt_ret

    # Combining liquidity components with ZSCORE normalization for stability
    liquidity_risk_scalar = (ZSCORE(spread_proxy) + ZSCORE(resid_tr)).fillna(0)

    # 3. Reactive macro-trend conditioning
    # Shorter 20-day window with 5-day delta for faster regime adaptation
    macro_trend = usdrub.rolling(20).mean().diff(5).apply(lambda x: (x > 0).astype(float) * 2 - 1)

    # 4. Signal integration and persistence enforcement
    # DECAYLINEAR(250) maintains structural low-turnover requirement
    raw_signal = divergence * liquidity_risk_scalar * macro_trend
    smoothed_signal = DECAYLINEAR(raw_signal, 250)

    # Cross-sectional rank finalization
    return RANK(smoothed_signal)