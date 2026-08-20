from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Gap Alpha: Normalized to prevent outlier dominance
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Corwin-Schultz style microstructure friction proxy
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Multi-horizon momentum: Residual 60-day + 5-day reversal
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mom_60 = DECAYLINEAR(resid_ret, 60)
    rev_5 = -DECAYLINEAR(ret, 5)

    # 4. Amihud Liquidity Gate: Softer threshold to improve coverage
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
    liq_gate = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0))) 

    # 5. Regime adjustment using Parkinson volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    z_reg = ZSCORE(vol_proxy * turnover_weight).clip(0, None)
    regime_gate = 1.0 / (1.0 + (z_reg ** 1.5))

    # 6. Combined Signal with component-wise damping
    # Apply regime gating individually to ensure signal stability
    mom_signal = (RANK(mom_60) + 0.5 * RANK(rev_5)) * liq_gate * regime_gate
    raw_signal = mom_signal - 0.25 * RANK(spread_proxy) + 0.15 * gap_alpha

    # 7. Final smoothing: Window 10 balances signal decay and turnover costs
    return RANK(EMA(raw_signal, 10))