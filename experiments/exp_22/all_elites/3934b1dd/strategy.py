from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN, DELTA, WMA_CN, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Volatility-weighted USDRUB regime trend.
    # Using a 252d trend smoothed by 60d EMA, scaled by inverse log-volatility to prevent regime noise.
    usd_regime = EMA(DELTA(np.log(usdrub), 252), 60)
    vol_damp = 1.0 / (TS_STD(ret, 60) + 1e-9)
    macro_bias = usd_regime * vol_damp

    # 2. Structural Momentum: Rank-based beta-neutral trend (252d).
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 3. Microstructure: Overnight Sentiment (gap) and Short-term reversal (ret).
    # Captures non-intraday information diffusion and immediate mean-reversion.
    gap = (o / c.shift(1)) - 1.0
    rel_vol = v / TS_MEAN(v, 60).replace(0.0, np.nan)
    overnight_sentiment = RANK(gap) * RANK(rel_vol)
    rev_signal = -ret.rolling(5).sum()

    # 4. Composite Signal: Blending momentum, reversal, and overnight sentiment.
    # Aggregated with Z-scores to ensure equal contribution from different signal scales.
    raw_signal = ZSCORE(trend) + 0.5 * ZSCORE(rev_signal) + 0.5 * ZSCORE(overnight_sentiment)
    final_signal = raw_signal * SIGN(macro_bias)

    # 5. Final Smoothing: WMA_CN(30) to reduce rank jitter.
    # Lowered from 60 to 30 to improve responsiveness to short-term reversals.
    smoothed_signal = WMA_CN(final_signal, 30)

    # Final cross-sectional ranking.
    return RANK(smoothed_signal)