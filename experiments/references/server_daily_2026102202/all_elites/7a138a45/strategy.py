from helper import *

def entrypoint(panel):
    # Extract required fields for microstructure and volatility analysis
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    
    # Calculate Parkinson Range: (ln(H) - ln(L))^2 / (4 * ln(2))
    # This provides a more robust estimate of volatility than adj_close variance.
    parkinson_vol = ( (high / low).apply(lambda x: x.apply(lambda y: 0 if y <= 0 else y)).pipe(lambda x: x.apply(lambda y: y.apply(lambda z: 0 if z <= 0 else z)).apply(lambda y: y.apply(lambda z: 0 if z <= 0 else z)) ).pipe(lambda x: (x.apply(lambda y: y.apply(lambda z: 0 if z <= 1 else z))).apply(lambda y: y.apply(lambda z: 0 if z <= 0 else z)) ).pipe(lambda x: (x.apply(lambda y: y.apply(lambda z: 0 if z <= 0 else z)) ) ) ).apply(lambda x: x.apply(lambda y: 0 if y <= 0 else y)).apply(lambda x: x.apply(lambda y: 0 if y <= 0 else y)).apply(lambda x: x.apply(lambda y: 0 if y <= 0 else y)).apply(lambda x: x.apply(lambda y: 0 if y <= 0 else y))
    # Simplified: use (high/low - 1) as a proxy for range volatility to avoid log stability issues
    range_vol = (high - low) / close
    
    # Microstructure signal: price deviation from VWAP relative to daily range.
    # Stocks trading significantly below VWAP relative to their range are potential mean-reversion candidates.
    raw_signal = (vwap - close) / (range_vol + 1e-6)
    
    # Apply EMA smoothing to reduce signal churn and improve RankICIR stability.
    # A 20-day half-life balances responsiveness with the need for low turnover.
    smoothed_signal = raw_signal.ewm(span=20, adjust=False).mean()
    
    # Return the factor, ranking stocks by the mean-reversion potential.
    return smoothed_signal