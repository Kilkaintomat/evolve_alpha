from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, EMA, SIGN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs safely
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Structural Momentum: 60-bar decay-weighted VWAP deviation
    # Longer windows improve persistence and reduce harmful signal turnover.
    vwap_dev = DECAYLINEAR(c / vw - 1, 60)

    # 2. Liquidity Tilt: Normalize by turnover relative to history
    # Prioritizes liquid names to reduce slippage costs in the long-only book.
    liquidity = RANK(vol / vol.rolling(60).mean())
    signal = vwap_dev * liquidity

    # 3. Residualization: Isolate idiosyncratic momentum against the market
    # Beta estimated on 250 bars for stability.
    beta = REGBETA(ret, mkt_ret, 250).shift(1)
    res_alpha = signal - beta * mkt_ret

    # 4. Macro Regime Conditioning: Use SIGN of FX trend to filter noise
    # This forces the signal to only activate when FX regimes align.
    fx_trend = SIGN(DECAYLINEAR(fx, 60))
    combined = res_alpha * fx_trend

    # 5. Smoothing: Final EMA to reduce churn
    # Ensures the factor aligns with the 3bp trading cost structure.
    smoothed = EMA(combined, 5)

    # 6. Normalization: Cross-sectional scaling
    return SCALE(ZSCORE(smoothed))