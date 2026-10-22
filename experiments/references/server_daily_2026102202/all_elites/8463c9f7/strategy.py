from helper import *

def entrypoint(panel):
    """
    Calculates a microstructure alpha based on price-to-VWAP deviation,
    smoothed via EMA to ensure signal persistence and lower turnover.
    """
    # Extract necessary price data for the microstructure signal
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    
    # Calculate relative price deviation from VWAP as a liquidity-pressure proxy
    # A positive deviation suggests short-term buying pressure relative to intraday average
    price_vwap_diff = (close - vwap) / vwap
    
    # Use EMA to smooth the signal, reducing high-frequency noise and lowering
    # turnover compared to standard rolling windows.
    # Decay factor alpha 0.05 targets a ~20 day information horizon.
    signal = price_vwap_diff.ewm(alpha=0.05, adjust=False).mean()
    
    # Return the smoothed signal. We rank this cross-sectionally later in the pipeline.
    # Inverting the signal as price-to-vwap often exhibits mean-reversion in short intervals.
    return -signal