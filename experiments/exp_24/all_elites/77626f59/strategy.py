from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic component: Sign-based residual to capture directional trend
    beta = REGBETA(ret, mkt_ret, 252)
    resid = ret - beta.shift(1) * mkt_ret
    idiosyncratic_signal = np.sign(resid)

    # 2. Microstructure: Corwin-Schultz spread smoothed for stability
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = RANK(hl_ratio.rolling(60).mean())

    # 3. Dynamic Liquidity: Volume-to-Volatility interaction penalty
    # Captured as (volume / std_ret) to identify price-impact and liquidity depth
    liq_penalty = RANK(value / (TS_STD(ret, 20) + 1e-9))

    # 4. Lead-lag: Correlation of stock return with lagged market return
    # Captures stale price reaction to macro movements
    mkt_lag = mkt_ret.shift(1)
    lead_lag = TS_CORR(ret, mkt_lag, 60)

    # 5. Regime-aware scaling: Tanh of market volatility to dampen during extreme regimes
    mkt_std = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(mkt_ret / mkt_std)

    # 6. Optimized Alpha Construction: Blending directional residuals and microstructure
    # Weights rebalanced to emphasize stable components (residual direction + lead-lag)
    raw_signal = (0.4 * idiosyncratic_signal + 0.3 * lead_lag - 0.2 * cs_spread + 0.1 * liq_penalty)

    # 7. Aggressive Smoothing: 252-bar decay window ensures lower annual churn
    # This forces the factor to act as a slow-moving cross-sectional signal
    smoothed_signal = DECAYLINEAR(raw_signal, 252)
    
    # Final signal application of regime mask to prune exposure in high-volatility
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)