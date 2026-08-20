from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_CORR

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
    vol = panel['volume'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol / vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with liquidity-beta interaction and lead-lag logic
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Lead-lag: correlate residual with lagged market return
    lead_lag = TS_CORR(resid_ret, mkt.shift(1), 60)
    momentum = momentum + 0.1 * RANK(lead_lag)

    # 4. Dynamic Macro regime modulator
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 30)

    # 5. Adaptive Microstructure Gate: Apply spread_proxy penalty only if liquidity is deteriorating
    amihud = (ret.abs() / (val + 1e-9))
    amihud_mean = amihud.rolling(60).mean().fillna(method='ffill')
    liq_cond = 1.0 * (amihud > amihud_mean)
    
    # 6. Combined Signal construction
    # Integrating conditional spread penalty to protect against liquidity-driven slippage
    raw_signal = RANK(momentum) + 0.3 * gap_alpha - 0.2 * liq_cond * RANK(spread_proxy)

    # 7. Final smoothing: EMA 10 balances responsiveness and stability
    return RANK(EMA(raw_signal * regime_mod, 10))