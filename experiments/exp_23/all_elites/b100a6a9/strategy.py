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

    # 1. Overnight microstructure mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = RANK(overnight_ret - intraday_ret)

    # 2. Volume-Price Divergence (VPD) to capture institutional pressure
    vol_change = val / val.rolling(20).mean()
    vpd = RANK(vol_change) - RANK(ret.rolling(20).mean())

    # 3. Residual momentum with R^2-based path quality filter
    # Shortened lookback to 20 due to decay horizon constraints
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 20) * RANK(RSQUARE_T(resid_ret, 60))

    # 4. Liquidity gate adapted to market-wide volatility
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(2.0 * (amihud_rel - 1.0))) # Reduced sensitivity

    # 5. Macro-regime adjustment for USDRUB volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100) # Reduced suppression

    # 6. Parkinson Regime filter to manage intraday volatility
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = DECAYLINEAR(parkinson**2, 40)
    regime_gate = 1.0 / (1.0 + np.exp(2.0 * (ZSCORE(vol_proxy) - 1.0))) # Reduced sensitivity

    # 7. Combined signal construction
    raw_signal = (0.4 * RANK(momentum) + 0.3 * RANK(vpd) + 0.3 * gap_alpha) * liq_gate * regime_adj * regime_gate

    # 8. Single-stage smoothing to manage turnover while preserving responsiveness
    return RANK(EMA(raw_signal, 10))