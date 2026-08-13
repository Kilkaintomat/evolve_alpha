from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN, DECAYLINEAR, CORR, SHIFT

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

    # 2. Reversal Component: Use 60-day decay instead of 21-day sum to reduce churn
    rev = RANK(DECAYLINEAR(r, 60))

    # 3. Microstructure: Parkinson range vol to dampen signal in high-vol regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(park, 60)

    # 4. Liquidity: Relative volume measure (Amihud-like)
    adv = TS_MEAN(v, 60)
    rel_liquidity = RANK(v / adv.replace(0, 1e-9))

    # 5. Lead-Lag: Correlation of stock ret with lagged market return
    # Captures information diffusion anomalies independent of standard momentum
    lead_lag = RANK(CORR(r, SHIFT(mkt_ret, 1), 60))

    # 6. Macro Regime: USDRUB continuous trend modulation
    # Using a normalized 252d trend instead of binary sign
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    usd_regime = np.tanh(usd_trend * 10.0)

    # 7. Composite Signal: Integration of trend, reversal, liquidity, and lead-lag
    raw_signal = (RANK(trend) * 0.4 - 0.2 * rev + 0.2 * rel_liquidity + 0.2 * lead_lag) * usd_regime
    
    # Normalize by Parkinson vol to dampen noisy high-vol trends
    final_signal = raw_signal / (vol_norm + 1e-9)

    # 8. Final rank cross-sectionally
    return RANK(final_signal)