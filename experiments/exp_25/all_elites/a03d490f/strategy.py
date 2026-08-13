from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_CORR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Beta-Residual return to isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 63)
    res_ret = ret - (beta.shift(1) * mkt_ret)

    # 2. Lead-Lag: Correlation between residual returns and lagged market returns
    lead_lag = TS_CORR(res_ret, mkt_ret.shift(1), 20)

    # 3. Microstructure friction: Parkinson Volatility proxy to gauge liquidity risk and microstructure noise
    parkinson = np.log(h / l) ** 2
    # Z-scoring ensures liquidity-risk component is comparable to momentum signals
    friction = ZSCORE(TS_CORR(res_ret, vol, 20)) - ZSCORE(parkinson)

    # 4. Dividend-yield intensity: Normalize dy to mitigate style-crowding
    # Using cross-sectional relative yield helps identify value-leaning alpha
    dy_intensity = ZSCORE(dy - TS_MEAN(dy, 60))

    # 5. Composite signal: Combine lead-lag, microstructure friction, and div-yield
    # We weight the components to provide a mix of information diffusion and structural microstructure alpha
    raw_alpha = (0.4 * ZSCORE(lead_lag)) + (0.3 * friction) + (0.3 * dy_intensity)

    # 6. Smoothing: Reduced window from 30 to 12 to resolve high autocorr and improve responsiveness
    # This keeps the signal active for the T+1 execution frame
    smoothed = DECAYLINEAR(raw_alpha, 12)

    # 7. Final cross-sectional ranking
    return RANK(smoothed)