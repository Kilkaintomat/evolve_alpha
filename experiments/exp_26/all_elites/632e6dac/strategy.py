from __future__ import annotations
import pandas as pd
from helper import ZSCORE, TS_MEAN, SHIFT, REGBETA, TS_CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and returns for residualization
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # Residual momentum component: beta-neutral return smoothed over 60 days
    beta = REGBETA(ret, mkt, 252)
    resid = ret - beta.shift(1) * mkt
    mom = EMA(resid, 60)

    # Liquidity scaling: reduce signal intensity in illiquid names using relative volume
    # This is an Amihud-like mechanism to avoid noise-driven alpha
    rel_vol = vol / TS_MEAN(vol, 60)
    liq_mom = mom * rel_vol

    # Volatility normalization: 252-day vol scaling to penalize drawdown-prone regimes
    # This stabilizes the Martin ratio by dampening highly erratic stocks
    vol_scale = 1.0 / (TS_MEAN(resid**2, 252).pow(0.5) + 1e-9)
    vol_norm_mom = liq_mom * vol_scale

    # Macro-conditioning: Trend of USDRUB over 20 days as a regime gate
    # Multiplying by sign of macro shift captures regime-dependence of cross-sectional performance
    usd_trend = usd - SHIFT(usd, 20)
    macro_gate = (usd_trend > 0).astype(float) * 2.0 - 1.0

    # Combine components and ZSCORE for cross-sectional robustness
    # Using ZSCORE mitigates the dominance of scale-unbounded momentum factors
    final_factor = ZSCORE(vol_norm_mom) * macro_gate

    # Return final alpha factor matrix
    return final_factor