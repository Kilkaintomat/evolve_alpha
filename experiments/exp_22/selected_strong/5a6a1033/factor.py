from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum: Beta-neutralized trend (60-day)
    beta = REGBETA(r, mkt_ret, 60).shift(1)
    res_ret = r - beta * mkt_ret
    trend = EMA(res_ret, 60)

    # 2. Reversal Component: 21-day to reduce turnover compared to 5-day revert
    rev = RANK(r.rolling(21).sum())

    # 3. Microstructure: Parkinson range vol to replace daily return standard deviation
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(park, 60)

    # 4. Liquidity: Relative volume measure (Amihud-like liquidity divergence)
    adv = TS_MEAN(v, 60)
    rel_liquidity = RANK(v / adv.replace(0, 1e-9))

    # 5. Macro Regime: USDRUB 252d trend to modulate signal exposure
    usd_regime = np.sign(usdrub / usdrub.shift(252) - 1.0)

    # 6. Composite Signal: Combine trend/volatility/liquidity with regime modulation
    # Normalize by Parkinson vol to dampen noisy high-vol trends
    raw_signal = (RANK(trend) * 0.5 - 0.3 * rev + 0.2 * rel_liquidity) * usd_regime
    final_signal = raw_signal / (vol_norm + 1e-9)

    # 7. Final ranking cross-sectionally
    return RANK(final_signal)