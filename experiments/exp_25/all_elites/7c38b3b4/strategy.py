from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary market data for microstructure and volume analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized Price-VWAP divergence
    # Measures intraday mean-reversion pressure
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Liquidity: Amihud illiquidity to gate signal sensitivity
    # Down-weights assets where returns are high relative to turnover
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).mean()
    liquidity_filter = -ZSCORE(amihud)

    # 3. Volume Anomaly: Relative volume shock
    # Uses rank-based normalization to capture institutional flow intensity
    avg_vol = TS_MEAN(vol, 60)
    vol_anomaly = TS_RANK(vol / (avg_vol + 1e-9), 20)

    # 4. Market Interaction: 1-day lagged market return effect
    # Capturing overnight feedback loop and microstructure momentum
    mkt_interact = mkt.shift(1)

    # 5. Composite Signal: Enforcing cross-sectional stability
    # Interaction term combines pressure, liquidity, and volume-flow metrics
    # TS_RANK on individual components reduces outlier sensitivity
    raw_signal = TS_RANK(pressure, 20) * vol_anomaly * liquidity_filter * TS_RANK(mkt_interact, 20)

    # 6. Dual-Decay smoothing to balance signal turnover and sensitivity
    # Increased decay windows to 40/160 to lower signal turnover under penalty
    fast = DECAYLINEAR(raw_signal, 40)
    slow = DECAYLINEAR(raw_signal, 160)
    smoothed = 0.6 * fast + 0.4 * slow

    # 7. Final cross-sectional ranking
    # Standardized output for long-only book ingestion
    return RANK(smoothed)