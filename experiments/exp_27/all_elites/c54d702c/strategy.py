from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, TS_CORR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data primitives
    lo = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # Macro context for regime conditioning

    # 1. Macro-conditioned trend component
    # Capture sensitivity to FX trends as a proxy for regime-specific risk appetite
    fx_trend = usdrub.pct_change(20).rolling(60).mean()
    beta = REGBETA(ret, mkt, 60)
    resid = ret - beta.shift(1) * mkt
    macro_tilt = ZSCORE(resid) * ZSCORE(fx_trend)

    # 2. Structural price-volume convergence signal
    # Replace short 19-day windows with 60-day windows to capture persistent trends
    adv60 = TS_MEAN(val, 60)
    price_mix = 0.5 * lo + 0.5 * vw
    # Correlation of price mix with liquidity (adv60) to identify institutional accumulation/distribution
    struct_base = TS_CORR(price_mix, adv60, 60)

    # 3. Microstructure exhaustion (VWAP divergence)
    # Use divergence from price as a mean-reversion anchor
    vwap_div = -1 * ZSCORE(vw / (lo + 1e-9) - 1)

    # 4. Composite Alpha Construction
    # Additive weighting avoids the turnover-exploding behavior of exponents
    # ZSCORE ensures each component contributes equally to the final ranking
    raw_alpha = ZSCORE(macro_tilt) + ZSCORE(struct_base) + ZSCORE(vwap_div)

    # Final cross-sectional rank for stable B2 book projection
    return RANK(raw_alpha)