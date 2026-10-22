from helper import *

def entrypoint(panel):
    # Extract required fields for microstructure analysis
    # We use adj_close for returns and close/vwap for execution bias
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    returns = panel["ret"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    
    # Compute price-to-VWAP ratio to detect intraday buying/selling pressure
    # Deviation of close from vwap relative to price
    # This captures if the stock is being 'pushed' at the close
    price_vwap_dev = (close - vwap) / close
    
    # Create a liquidity-weighted impact proxy using absolute returns
    # High return / low volume regimes often indicate liquidity-driven price distortion
    # Rolling 10-day volatility of returns serves as a proxy for the 'noise' in the deviation
    vol_proxy = returns.rolling(10, min_periods=5).std()
    
    # Signal: Mean revert the price-VWAP deviation, conditioned by volatility.
    # We negate the signal because stocks that deviate positively from VWAP 
    # often show mean-reversion in the next period.
    signal = -price_vwap_dev / (vol_proxy + 1e-6)
    
    # Apply a gentle decay to dampen high-frequency noise and lower turnover
    # compared to raw daily signals.
    smoothed_signal = signal.ewm(span=5, adjust=False).mean()
    
    # Return the ranking signal; cross-sectional ordering is the objective.
    # Using ZSCORE ensures the factor is centered and scaled across the cross-section.
    return ZSCORE(smoothed_signal)