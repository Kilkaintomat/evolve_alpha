from helper import *

def entrypoint(panel):
    # Extract pricing and volume for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Microstructure pressure: Deviation of price from VWAP
    # Captures liquidity-driven selling pressure or accumulation
    divergence = (close - vwap) / (vwap + 1e-9)

    # 2. Amihud-style volatility normalization
    # Normalize range by volume to reduce noise in low-liquidity events
    range_val = (high - low).replace(0, 1e-6)
    vol_norm = range_val / (volume + 1e9)

    # 3. Combine and apply longer-horizon decay (40 bars)
    # Longer decay window reduces turnover churn and captures persistence
    raw_signal = divergence / (vol_norm + 1e-9)
    smoothed_signal = DECAYLINEAR(raw_signal, 40)

    # 4. Cross-sectional ranking
    # ZSCORE ensures robust relative ordering across the 50-name cross-section
    return ZSCORE(smoothed_signal)