from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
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
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Microstructure cost proxy: normalized by median volume to estimate cost per liquidity unit
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)

    # 3. Residual momentum with R^2-based path quality filter to ensure trend consistency
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum_base = DECAYLINEAR(resid_ret, 60)
    trend_quality = RSQUARE_T(resid_ret, 60)
    momentum = momentum_base * RANK(trend_quality)

    # 4. Volume-Price Divergence: ZSCORE of (Return / Vol Change) to capture accumulation/distribution
    vol_change = (val / val.shift(1)) - 1.0
    vp_div = ZSCORE(ret / (vol_change + 1e-6))

    # 5. Macro-regime adjustment for FX volatility to dampen signal noise during macro shocks
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 6. Amihud liquidity gate with softened intensity to prevent signal saturation
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))

    # 7. Combined raw signal construction
    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.2 * RANK(vp_div)

    # 8. Parkinson Regime gate with 60-day EMA to capture persistent volatility regimes
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = EMA(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 9. Use 21-bar DECAYLINEAR to improve stability and signal persistence, reducing turnover penalty
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 21))