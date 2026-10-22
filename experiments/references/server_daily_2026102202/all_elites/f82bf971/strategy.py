from helper import *

def entrypoint(panel):
    # Extract necessary inputs for microstructure analysis
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    
    # 1. Microstructure pressure: Deviation of closing price from VWAP.
    # Negative values indicate price is underperforming the average volume cost, 
    # often suggesting temporary liquidity-driven selling pressure.
    price_vwap_dev = (close - vwap) / (vwap + 1e-9)
    
    # 2. Volatility regime: Use Parkinson range (high/low) to capture intraday 
    # dispersion. This is less prone to the style-saturation of daily std.
    parkinson_vol = (high / (low + 1e-9)).rolling(20, min_periods=10).mean()
    
    # 3. Combine: Identify names where closing price is depressed relative to VWAP
    # while volatility is relatively controlled. 
    # We use a 10-day decay to smooth the signal and reduce churn.
    raw_alpha = -DECAYLINEAR(price_vwap_dev, 10)
    
    # 4. Filter by volatility regime: Normalize the alpha by current Parkinson vol.
    # This prioritizes names that have stable intraday ranges, avoiding lottery-like
    # stocks with extreme high-low spreads.
    factor = raw_alpha / (parkinson_vol + 1e-9)
    
    # 5. Final ranking across cross-section: return values for sorting.
    return factor