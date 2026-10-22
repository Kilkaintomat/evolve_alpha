from helper import *

def entrypoint(panel):
    # Extract required fields for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure Signal: Price-to-VWAP deviation
    # Measures intraday liquidity imbalances; high positive deviation suggests 
    # price was pushed, predicting potential mean reversion.
    price_gap = (close / (vwap + 1e-9)) - 1

    # 2. Normalization: Parkinson Range Volatility
    # Normalizing by high/low range improves signal quality during volatile sessions.
    # We add 1e-6 to avoid division by zero.
    range_vol = (high - low) / (close + 1e-9)
    normalized_gap = price_gap / (range_vol.rolling(10, min_periods=5).mean() + 1e-6)

    # 3. Residualization: Beta-neutralize the signal
    # Subtracting the beta component ensures the signal reflects stock-specific 
    # liquidity dynamics rather than market exposure.
    beta = REGBETA(ret, mkt_ret, 250)
    signal = normalized_gap - (beta.shift(1) * mkt_ret)

    # 4. Smoothing: DECAYLINEAR
    # Longer decay (30-day) balances signal persistence with turnover costs,
    # addressing the high signal turnover observed in previous iterations.
    smoothed_signal = DECAYLINEAR(signal, 30)

    # 5. Final Scaling
    # ZSCORE ensures the factor is centered and scaled cross-sectionally,
    # providing a stable input for the ranking harness.
    return ZSCORE(smoothed_signal)