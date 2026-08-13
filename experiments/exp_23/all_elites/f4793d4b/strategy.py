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

    # 2. Improved Microstructure: Corwin-Schultz spread estimator
    # Using rolling high/low ratios to capture intraday liquidity friction
    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))

    # 3. Multi-horizon momentum: Residual 60-day + 5-day reversal
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mom_60 = DECAYLINEAR(resid_ret, 60)
    rev_5 = -DECAYLINEAR(ret, 5)

    # 4. Amihud Liquidity Gate: Softer threshold to improve coverage
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))

    # 5. Regime adjustment using Parkinson volatility
    # Additive scaling ensures signal persistence during high vol
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    z_reg = ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None)
    regime_adj = 1.0 - (0.2 * z_reg.clip(0, 1)) # Additive reduction

    # 6. Combined Signal with component-wise damping
    mom_signal = (RANK(mom_60) + 0.5 * RANK(rev_5)) * liq_gate * regime_adj
    raw_signal = mom_signal - 0.25 * spread_est + 0.15 * gap_alpha

    # 7. Final smoothing: Increased to 20 to reduce turnover costs
    return RANK(EMA(raw_signal, 20))