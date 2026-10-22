from helper import *

def entrypoint(panel):
    """
    Computes a microstructure alpha factor: price-VWAP deviation normalized by liquidity 
    and volatility, then smoothed for persistence.
    """
    # Extract required fields
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    ret = panel["ret"].unstack("secid")

    # 1. Microstructure signal: normalized price-VWAP deviation
    # (close / vwap) - 1 captures the intraday drift.
    # Using ZSCORE per bar to standardize the cross-section.
    price_gap = ZSCORE((close / vwap) - 1)

    # 2. Liquidity and Volatility adjustment
    # Use 20-bar mean turnover to weight by execution capacity.
    # Divide by trailing 20-day standard deviation of returns (volatility) 
    # to prioritize high-conviction, stable signals over noisy outliers.
    liq_avg = turnover.rolling(20, min_periods=10).mean()
    vol = ret.rolling(20, min_periods=10).std()
    
    # Combine: (PriceGap) * (Liquidity) / (Volatility + 1e-6)
    # We negate the signal to capture mean-reversion, as positive gaps 
    # relative to VWAP tend to reverse.
    raw_signal = -price_gap * liq_avg / (vol + 1e-6)

    # 3. Apply smoothing
    # Increase window to 25 to reduce turnover, as per turnover_reduction insight.
    # This stabilizes the ranking against noise.
    smoothed_signal = DECAYLINEAR(raw_signal, 25)

    # Final cross-sectional rank allows the harness to select the top names.
    return RANK(smoothed_signal)