from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum with trend-consistency check
    # Using TS_SUM(SIGN) helps confirm the persistence of a trend over the period
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    consistency = TS_SUM(np.sign(resid_ret), 20)
    momentum = EMA(resid_ret, 60) * (consistency / 20.0)

    # 2. Volume-Price Interplay (20-day correlation)
    # Detects institutional conviction via positive price-volume correlation
    vol_price_corr = TS_CORR(ret, vol, 20)
    
    # 3. Macro-Regime Filter: Sigmoid-damped FX volatility
    # Prevents extreme volatility shocks from dominating the signal
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    fx_vol = fx_ret.rolling(60).std()
    regime_adj = 1.0 / (1.0 + np.exp(fx_vol * 100))

    # 4. Composite signal generation
    # Combining momentum, conviction, and macro-filtering
    raw_signal = (momentum + 0.5 * vol_price_corr) * regime_adj

    # 5. ZSCORE for robust ranking
    # Normalizing reduces the impact of outliers and improves rank stability
    return ZSCORE(raw_signal)