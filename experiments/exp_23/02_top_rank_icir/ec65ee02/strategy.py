from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    imoex = panel['imoex'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition for mean-reversion signals
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with liquidity-beta and Amihud anomaly interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Liquidity-beta coupling to capture risk premium
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    # Coupling momentum with non-linear liquidity spike interaction
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta)) * (1.0 - 0.1 * RANK(amihud))

    # 4. Long-term mean reversion factor
    long_term_rev = (close / TS_MAX(high, 252)) - 1.0

    # 5. Macro regime modulator: Trend filter on IMOEX to capture systemic risk regimes
    imoex_trend = (imoex / imoex.shift(252)) - 1.0
    regime_mod = 1.0 - 0.5 * RANK(imoex_trend.abs())

    # 6. Continuous Amihud Liquidity Gate
    amihud_rel = (ret.abs() / (val + 1e-9)) / amihud.fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal with microstructure and mean-reversion mechanics
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev)

    # 8. Turnover-weighted Parkinson Regime adjustment
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(60).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 9. Final smoothing: EMA adjusted to 10 to balance responsiveness and turnover penalty
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))