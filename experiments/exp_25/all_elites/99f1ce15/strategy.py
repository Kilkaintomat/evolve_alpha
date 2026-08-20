from __future__ import annotations
import pandas as pd
from helper import RANK, REGBETA, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and context inputs
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure Efficiency: VWAP divergence
    # Measures cost of liquidity provision; price below VWAP is often a reversal signal
    divergence = (c - vw) / (vw + 1e-9)

    # 2. Macro-Conditioning: Sensitivity to USDRUB
    # Using rolling beta to capture regime-specific macro-sensitivity
    macro_sens = REGBETA(divergence, usdrub, 60)

    # 3. Combine signals and residualize against IMOEX (Beta Neutrality)
    # Residualizing ensures the alpha is stock-specific rather than market-beta driven
    raw_factor = divergence * macro_sens
    beta_est = REGBETA(raw_factor, mkt, 250)
    beta_residual = raw_factor - (beta_est.shift(1) * mkt)

    # 4. Smoothing and Normalization
    # Increase EMA window to 90 bars to improve decay horizon and drastically reduce churn
    smoothed = EMA(beta_residual, 90)
    
    # 5. Use RANK to normalize cross-sectional inputs
    # This mitigates sensitivity to extreme outliers found in ZSCORE
    return RANK(smoothed)