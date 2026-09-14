from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, REGBETA, EMA, RANK, DELTA, SIGNEDPOWER, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation, ensuring they are aligned by secid
    # Using adj_close logic via ret and mkt_ret for consistent alpha estimation
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Market-Neutral Residual Momentum
    # Increased REGBETA window to 60 to capture more stable beta sensitivity,
    # reducing idiosyncratic noise in the residual return estimation.
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - SHIFT(beta, 1) * mkt
    
    # 2. Trend Persistence and Reversal Components
    # Use DECAYLINEAR to capture trends while maintaining reactivity.
    # SIGNEDPOWER(0.5) dampens extreme outlier influence, improving robustness.
    mom = SIGNEDPOWER(DECAYLINEAR(resid_ret, 20), 0.5)
    
    # Reduced reversal weight to -0.2 to prevent the signal from overpowering
    # the momentum component and increasing churn.
    rev = -0.2 * DELTA(ret, 1)

    # 3. Component Normalization
    # ZSCORE components before combination to ensure they share a common scale,
    # preventing high-variance signals from dominating the final factor.
    raw_signal = ZSCORE(mom) + ZSCORE(rev)

    # 4. Robust Liquidity-Adjusted Volatility Scaling
    # Re-introducing liquidity-based scaling to dampen signals during low-liquidity
    # or high-volatility noise periods, which significantly reduces unnecessary turnover.
    vol_scale = RANK(h - l) / (RANK(v) + 1e-9)

    # 5. Smoothing for Stability
    # Increased EMA span to 30 (from 10) to prioritize signal persistence
    # and reduce transaction costs, aligning with turnover regularization targets.
    factor = EMA(raw_signal * vol_scale, 30)

    # 6. Cross-sectional normalization
    # ZSCORE facilitates consistent cross-sectional ranking at each bar,
    # which is generally more stable than raw ranking for downstream book construction.
    return ZSCORE(factor)