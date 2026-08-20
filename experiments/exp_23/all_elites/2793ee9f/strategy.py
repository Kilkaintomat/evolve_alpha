from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, DECAYLINEAR, SIGNEDPOWER, RANK, TS_MIN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data for idiosyncratic and liquidity analysis
    adj_c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_turnover = turnover.mean(axis=1) # Market-wide liquidity proxy

    # 1. Idiosyncratic Alpha: Beta-neutralized return signal
    # Capture idiosyncratic performance by stripping out systematic market beta
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    sig_mag = SIGNEDPOWER(resid_ret, 0.5)

    # 2. Liquidity Alpha: Sensitivity to market-wide liquidity shocks
    # Capture how the stock reacts to aggregate liquidity (Amihud-style channel)
    liq_beta = REGBETA(resid_ret, mkt_turnover, 60)
    liq_alpha = -1.0 * liq_beta # Bet against liquidity-sensitive junk

    # 3. Robust Volatility Scaling: Normalized Parkinson Range
    # Log-transform and rank volatility to prevent outliers from dominating the signal denominator
    raw_parkinson = (h / (l + 1e-8)).apply(np.log1p)
    vol_scale = ZSCORE(raw_parkinson.rolling(20).mean())

    # 4. Path Quality: Penalize drawdown-heavy assets to improve Martin Recency
    # TS_MIN identifies stocks in persistent downward drift
    drawdown_penalty = TS_MIN(resid_ret.rolling(20).sum(), 20).clip(upper=0)

    # 5. Signal Synthesis: Combine Idiosyncratic, Liquidity, and Quality factors
    # Decay window kept moderate (60) to balance signal responsiveness with turnover costs
    core_signal = DECAYLINEAR(sig_mag, 60) + (liq_alpha * 0.2)
    final_factor = (core_signal / (1.0 + vol_scale)) + (drawdown_penalty * 0.1)
    
    # 6. Final Ranking: Ensure cross-sectional comparability
    return RANK(final_factor)