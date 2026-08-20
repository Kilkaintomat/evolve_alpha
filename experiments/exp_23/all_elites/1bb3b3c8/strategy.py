from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility
    # Used to adjust sensitivity during high-volatility market regimes
    fx_vol = (panel['usdrub'].unstack('secid').diff().rolling(60).std())
    regime_adj = 1.0 / (np.sqrt(fx_vol + 1e-4))

    # 2. Overnight Gap Reversal: Captures mean-reversion of overnight jumps
    # High-alpha component for liquidity-driven markets
    gap = (open_p / close.shift(1)) - 1.0
    gap_signal = -RANK(gap)

    # 3. Residual Momentum: Idiosyncratic component with 40-bar decay
    # Window aligned with the observed information decay horizon
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)

    # 4. Liquidity Pressure: Relative turnover shock
    # Captures microstructure pressure without the noise of the old VWAP logic
    rel_turnover = val / val.rolling(60).median()
    liq_shock = RANK(rel_turnover.pct_change(5))

    # 5. Parkinson dispersion for volatility-aware scaling
    # Additive instead of multiplicative to avoid over-penalizing high-vol names
    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_damp = EMA(park, 60)

    # 6. Composite Alpha: Combining momentum, gap, and liquidity shocks
    # Additive weighting improves stability of the book ranking
    raw_signal = (momentum + 0.5 * gap_signal + 0.3 * liq_shock) * regime_adj
    scaled_signal = raw_signal + 0.1 * vol_damp

    # 7. Final cross-sectional normalization ensures robust selection
    return RANK(scaled_signal)