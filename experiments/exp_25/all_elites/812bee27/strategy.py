from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, DELTA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, context, and volume data
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Dynamic Liquidity Proxy: Decay-weighted Amihud to prioritize recent shocks
    # Uses DECAYLINEAR to improve responsiveness vs static EMA
    amihud = abs(ret) / (turnover + 1e-9)
    amihud_decay = DECAYLINEAR(amihud, 60)

    # 2. Microstructure Frictions: Corwin-Schultz spread proxy
    # Captures price range dynamics as a liquidity-risk signal
    spread = (np.log(h / l) ** 2)
    spread_avg = EMA(spread, 60)

    # 3. Liquidity Risk Factor: Blend of liquidity friction and spread
    # Normalize by cross-sectional ZSCORE to increase signal contrast
    liq_factor = ZSCORE(amihud_decay) + ZSCORE(spread_avg)

    # 4. Macro-Conditioned Tilt: Short-term (21-bar) USDRUB regime sign
    # Adapts sensitivity to FX volatility regimes more rapidly than 252-day trends
    macro_regime = np.sign(DELTA(usdrub, 21))
    
    # Combine and rank for cross-sectional stability
    # The multiplication by macro_regime dynamically flips the liquidity-risk premium
    final_signal = liq_factor * macro_regime
    
    return RANK(final_signal)