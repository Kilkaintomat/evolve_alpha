from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Captured with a 10-day EMA to balance sensitivity and noise reduction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure: Milder log-dampened scaling
    # Parkinson range for cleaning noisy intraday volatility data; log reduces sensitivity
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
    scale = 1.0 / (np.log(1.0 + vol_term_struct) + 1e-9)

    # 3. Residual Trend Component
    # Beta-neutralized trend with 60-day window for stability
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Lottery Effect Penalty: 40-day lookback for robust junk suppression
    lottery_penalty = RANK(TS_MAX(ret, 40))

    # 5. Overnight component: Smoothed gap signal with volume context
    # Use 10-day EMA of gaps to further reduce sensitivity to overnight noise
    gap = (o / c.shift(1)) - 1.0
    gap_ema = EMA(gap, 10)
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap_ema) * RANK(rel_vol)

    # 6. Macro-conditional trigger: USDRUB trend to dampen signals in regime shifts
    # If the currency is trending, we reduce our active risk exposure
    fx_trend = RANK(fx / fx.shift(20) - 1.0)
    regime_mask = 1.0 - (fx_trend.abs() * 0.5)

    # 7. Composite construction
    # Combine signals and apply volume, regime, and volatility scaling
    raw_signal = (0.35 * trend_signal + 0.35 * gap_signal - 0.20 * cs_spread - 0.10 * lottery_penalty)
    final_signal = raw_signal * scale * regime_mask

    # 8. Final ranking: Rank the combined composite factor
    return RANK(final_signal)