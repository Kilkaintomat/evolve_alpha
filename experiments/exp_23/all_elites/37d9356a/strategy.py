from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime: Faster reaction to FX and Oil volatility (20-day vs 120-day)
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(20).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(20).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Institutional Flow: VWAP divergence scaled by rank of value turnover
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Residual Momentum: Idiosyncratic component with lengthened decay (252 days) to improve turnover
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Mechanism: Relative Liquidity Gap (New component)
    # Captures liquidity-driven reversals as distinct from price momentum
    median_val = val.rolling(60).median()
    liq_gap = (val / (median_val + 1e-6)) - 1.0

    # 5. Volatility Scaling and Stability Filter
    ret_vol = TS_STD(ret, 60)
    vol_scale = 1.0 / (ret_vol + 1e-6)
    path_quality = 1.0 - TS_RANK(ret_vol, 120)

    # 6. Volatility Cap: Dynamic risk management for high-volatility stocks
    # Dampens weights for stocks entering high-drawdown periods
    vol_cap = 1.0 / (1.0 + np.exp(10 * (ret_vol - ret_vol.rolling(60).mean())))

    # 7. Composite Alpha Construction
    # Integrating momentum, microstructure (VWAP), liquidity (gap), and risk controls
    raw_signal = (momentum - 0.1 * vwap_signal + 0.2 * liq_gap) * regime_adj * vol_scale * path_quality * vol_cap

    # 8. Final normalization as raw rank to preserve signal intensity contrast
    return RANK(raw_signal)