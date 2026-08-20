from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Amihud liquidity friction proxy with dynamic decay
    # Measures the cost of liquidity: returns per unit of trading volume
    amihud = abs(ret) / (turnover + 1e-9)
    liq_friction = DECAYLINEAR(amihud, 21)

    # 2. Corwin-Schultz microstructure spread proxy
    # High-Low ratio as a proxy for bid-ask spread and microstructure noise
    cs_spread = np.log(h / l) ** 2
    cs_spread_smooth = EMA(cs_spread, 21)

    # 3. Macro regime conditioning: 21-bar FX trend magnitude
    # Use a continuous scaling factor based on the relative change in USDRUB
    fx_delta = DELTA(usdrub, 21)
    fx_scale = fx_delta / usdrub.rolling(60).mean().shift(1)

    # 4. Integrate liquidity risk with regime-modulated scaling
    # Combining frictions (Amihud + Spread) and applying macro regime filter
    raw_alpha = (RANK(liq_friction) + RANK(cs_spread_smooth)) * fx_scale

    # 5. Final output normalized via cross-sectional rank
    # RANK ensures robustness to outliers and keeps factor turnover manageable
    return RANK(raw_alpha)