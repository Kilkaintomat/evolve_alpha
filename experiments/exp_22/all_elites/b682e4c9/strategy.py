from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Continuous Macro-Conditioning: Use milder tanh to smooth regime transitions.
    # Using a smaller multiplier makes the regime factor more continuous and less binary.
    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_trend * 2.0)

    # 2. Risk Control: Parkinson range volatility dampener, window 15d for faster responsiveness.
    # Faster window allows volatility filters to activate quickly during sudden market stress.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 15)) + 1.0)

    # 3. Residual Trend: 126d decay-linear residual momentum.
    # Standardized residual momentum remains the core alpha engine.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 126)

    # 4. Lead-lag mechanism: Capture cross-sectional information diffusion.
    # Correlating stock returns with lagged market returns identifies sensitive names.
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 20)

    # 5. Liquidity: Amihud liquidity shock to capture trading friction.
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 63) + 1e-9)

    # 6. Composite Construction: Blend trend, lead-lag, and liquidity.
    # Added lead_lag to the composite to capture information diffusion effects.
    raw_signal = (0.6 * trend * usd_regime + 0.2 * lead_lag - 0.2 * liq_shock) * vol_dampener

    # 7. Non-linear activation: Softened exponent 1.4 to amplify tails.
    # Using 40-bar DECAYLINEAR smoothing to reduce churn and maintain stability.
    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 40), 1.4)

    return RANK(final_signal)