from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized gap alpha to capture mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Residual Momentum: Idiosyncratic skill extraction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 3. Macro-conditioning: Trend-based multiplier using USDRUB to capture FX sensitivity
    # This dampens idiosyncratic momentum during volatile or trending macro periods
    usd_trend = (usdrub / usdrub.shift(20)) - 1.0
    momentum = momentum * (1.0 + 0.5 * RANK(usd_trend))

    # 4. Volatility-of-Volatility: Risk premium adjustment
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_of_vol = TS_STD(parkinson, 20)

    # 5. Amihud Liquidity Gate with moderate sigmoid sensitivity
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 6. Combined signal with dynamic weighting and cost penalties
    # We subtract vol_of_vol to target lower-risk idiosyncratic return
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha - 0.1 * RANK(vol_of_vol)

    # 7. Regime adjustment using turnover and volatility proxy
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None))

    # 8. Final EMA smoothing (12-day window) to balance responsiveness vs turnover
    return RANK(EMA(raw_signal * regime_gate, 12))