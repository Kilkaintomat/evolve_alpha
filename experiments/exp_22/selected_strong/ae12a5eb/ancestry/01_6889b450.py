from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Trend: Use 30d beta for regime responsiveness
    beta = REGBETA(ret, mkt_ret, 30).shift(1)
    res_ret = ret - beta * mkt_ret
    # Use 20d EMA trend strength for consistent momentum signal
    trend_signal = RANK(EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9))

    # 2. Microstructure Gap Factor: Normalized cross-sectionally to reduce noise
    # ZSCORE ensures the gap anomaly doesn't create extreme univariate outliers
    overnight = (o / c.shift(1) - 1.0)
    intraday = (c / o - 1.0)
    gap_anomaly = ZSCORE(overnight - intraday)

    # 3. Liquidity: Localized 5d Amihud shock to capture rapid liquidity shifts
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = ZSCORE(amihud - TS_MEAN(amihud, 5))

    # 4. Volatility Regime: Dampen signal strength during high-vol regimes
    mkt_vol = TS_STD(mkt_ret, 20)
    regime_dampener = 1.0 / (1.0 + mkt_vol / (TS_MEAN(mkt_vol, 252) + 1e-9))

    # 5. Composite signal construction
    # Combined signals weighted to balance trend persistence and liquidity-sensitive mean reversion
    raw_signal = (0.5 * trend_signal + 0.3 * gap_anomaly - 0.2 * liq_shock) * regime_dampener

    # 6. Final rank with adjusted 24d DECAYLINEAR smoothing to reduce churn and improve stability
    # 24d window aligns better with the observed IC decay horizon
    return RANK(DECAYLINEAR(raw_signal, 24))