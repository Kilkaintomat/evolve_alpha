from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro Regime Adjustment: Log-normalized FX volatility prevents extreme scaling in quiet markets
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).abs().rolling(60).mean()
    regime_adj = 1.0 / (np.log1p(fx_vol * 100) + 1.0)

    # 2. Residual Momentum: Idiosyncratic drift with a moderate 120-day decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 3. Path Quality/Volatility Filter: Stability of residuals over a 60-day window
    # Reduces sensitivity to high-dispersion, noisy assets
    res_std = TS_STD(resid_ret, 60)
    stability_mask = RANK(-res_std)

    # 4. Microstructure: VWAP divergence scaled by liquidity
    # Uses RANK to avoid extreme outliers in turnover values
    vwap_div = (close / (vwap + 1e-6) - 1.0)
    micro_signal = vwap_div * RANK(val)

    # 5. Composite Construction: Momentum dominant, attenuated by micro and macro
    # Stability mask helps in preventing drawdowns during regime shifts
    raw_signal = (momentum - 0.2 * micro_signal) * regime_adj * stability_mask

    # 6. Final cross-sectional normalization using RANK to bound the influence per asset
    # Using rank instead of ZSCORE effectively limits the impact of outlier names
    return RANK(raw_signal)