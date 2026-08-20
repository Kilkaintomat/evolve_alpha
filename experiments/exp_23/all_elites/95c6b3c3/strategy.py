from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Improved Gap Alpha: Capture overnight reversal with relative volume scaling
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Dynamic microstructure cost: sigmoid transform of spread relative to turnover
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
    # Apply sigmoid to focus penalty only on extreme outliers
    spread_penalty = 1.0 / (1.0 + np.exp(-10.0 * (spread_proxy - spread_proxy.rolling(60).median())))

    # 3. Residual Momentum with path-quality (RSQUARE_T) and sign consistency filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Sign consistency: weight by frequency of positive returns over 60 bars
    sign_consistency = (resid_ret > 0).rolling(60).sum() / 60.0
    momentum = DECAYLINEAR(resid_ret, 60) * RSQUARE_T(ret, 60) * sign_consistency

    # 4. Macro regime modulator: Dampen factor when USDRUB is volatile
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 5. Continuous Amihud Liquidity Gate with sigmoid transform
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))

    # 6. Combined Signal
    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.2 * RANK(spread_penalty) + 0.4 * gap_alpha

    # 7. Turnover-weighted Parkinson Regime adjustment
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final smoothing: Increased window to 21 bars to reduce turnover and churn
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 21))