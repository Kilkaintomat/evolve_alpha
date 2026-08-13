from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum: Idiosyncratic component extraction
    # A 60-day beta estimation provides a dynamic balance between market-neutrality and speed
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Macro-conditioning: Tilt residue by macro trends to find structural alpha
    # Using 120-day windows to filter out short-term macro noise and avoid high turnover
    usd_trend = (usdrub / usdrub.shift(120)) - 1.0
    brent_trend = (brent / brent.shift(120)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 120) * (1.0 + RANK(usd_trend) + RANK(brent_trend))

    # 3. Microstructure: VWAP divergence as a mean-reverting signal
    # Normalizing by VWAP creates a liquidity-sensitive signal independent of pure momentum
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    micro_signal = ZSCORE(vwap_div)

    # 4. Liquidity Constraint: Amihud proxy to penalize illiquid names
    # Using RANK on the Amihud metric prevents idiosyncratic noise from dominating the signal
    amihud = (resid_ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_adj = RANK(-amihud)

    # 5. Composite signal integration
    # The alpha is defined as macro-conditioned momentum minus micro-divergence, weighted by liquidity
    # Non-linear scaling ensures that liquidity and momentum contribute balanced information
    raw_signal = (momentum - 0.5 * micro_signal) * liq_adj

    # 6. Final normalization and ranking
    # RANK ensures cross-sectional stability which is critical for long-only book management
    return RANK(raw_signal)