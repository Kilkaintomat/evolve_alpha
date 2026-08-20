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

    # 1. Residual Momentum: Beta-neutralized trend (60-day window for stability)
    beta = REGBETA(r, mkt_ret, 60).shift(1)
    res_ret = r - beta * mkt_ret
    trend = EMA(res_ret, 60)

    # 2. Reversal Component: Use 60-day EMA to reduce churn compared to short-term sums
    rev = RANK(EMA(r, 60))

    # 3. Microstructure: Corwin-Schultz spread proxy to capture liquidity frictions
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 4. Volatility Normalization: Parkinson range vol to dampen signal in high-vol regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(park, 60)

    # 5. Liquidity: Relative volume measure (Amihud-like) for flow pressure identification
    adv = TS_MEAN(v, 60)
    rel_liquidity = RANK(v / adv.replace(0, 1e-9))

    # 6. Lead-Lag: Correlation of stock ret with lagged market return
    lead_lag = RANK(CORR(r, SHIFT(mkt_ret, 1), 60))

    # 7. Macro Regime: USDRUB continuous trend modulation
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    usd_regime = np.tanh(usd_trend * 10.0)

    # 8. Composite Signal: Integration of trend, reversal, liquidity, and lead-lag
    # Weights adjusted to incorporate CS_spread as an independent friction source
    raw_signal = (RANK(trend) * 0.35 - 0.15 * rev + 0.15 * rel_liquidity + 0.2 * lead_lag - 0.15 * cs_spread) * usd_regime
    
    # Normalize by Parkinson vol to dampen noisy high-vol inputs
    final_signal = raw_signal / (vol_norm + 1e-9)

    # Final cross-sectional ranking
    return RANK(final_signal)