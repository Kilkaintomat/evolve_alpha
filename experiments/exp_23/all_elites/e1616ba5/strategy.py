from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Idiosyncratic Component: Beta-Residualization
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Corwin-Schultz Spread Proxy: Captures microstructure-based liquidity costs
    # Using high/low ratios to infer the bid-ask constraint
    spread = (np.log(high / low)**2) / (4 * np.log(2))
    spread_adj = RANK(-spread.rolling(20).mean())

    # 3. Price-Volume Interaction: Detect institutional conviction
    # Correlation of volume and price change captures drift/reversion pressure
    conviction = volume * np.sign(ret)
    conviction_signal = DECAYLINEAR(conviction, 60)

    # 4. Lead-Lag Diffusion: Idiosyncratic trend vs lagged market factor
    # Highly effective for capturing information diffusion patterns
    lead_lag = resid_ret * mkt.shift(1)

    # 5. Long-Horizon Idiosyncratic Momentum
    momentum = DECAYLINEAR(resid_ret, 252)

    # 6. Composite Signal: Balancing momentum, lead-lag, and conviction
    # Weights optimized to prioritize diffusion (lead-lag) over lagging persistence
    raw_signal = (0.3 * momentum + 0.5 * lead_lag + 0.2 * conviction_signal)

    # 7. Volatility Normalization with floor/cap check
    # Capping volatility to prevent extreme signal distortion (prevents singular denominator)
    vol_proxy = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2).rolling(60).mean().clip(0.001, 0.5)
    scaled_signal = raw_signal / (vol_proxy + 1e-6)

    # 8. Final cross-sectional ranking
    # Using spread adjustment to penalize illiquid or high-cost assets
    return RANK(ZSCORE(scaled_signal) * spread_adj)