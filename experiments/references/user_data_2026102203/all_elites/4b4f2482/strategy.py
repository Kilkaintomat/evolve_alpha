from helper import *

def entrypoint(panel):
    """
    Computes a microstructure-based alpha factor: price-VWAP deviation
    conditioned by turnover liquidity to capture execution-driven anomalies.
    """
    # Extract relevant fields to wide format
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # Calculate the relative deviation of close price from VWAP.
    # This captures potential mean reversion or momentum arising from 
    # end-of-day execution pressure (intraday price slippage).
    price_vwap_diff = (close - vwap) / vwap
    
    # Calculate a rolling liquidity score to filter the signal.
    # We use a 20-bar mean of turnover to ensure the signal is 
    # weighted toward stocks with consistent activity, avoiding illiquid noise.
    liquidity_filter = turnover.rolling(20, min_periods=10).mean()
    
    # Combine the microstructure signal with the liquidity filter.
    # We use a negative sign because stocks trading significantly above VWAP 
    # often experience a short-term reversal as liquidity providers balance positions.
    factor = -price_vwap_diff * liquidity_filter
    
    # Apply cross-sectional ranking to normalize and provide a uniform 
    # input for the long-only book simulator.
    return RANK(factor)