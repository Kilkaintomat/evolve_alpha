from helper import RANK, ZSCORE, TS_STD, DECAYLINEAR

def entrypoint(panel):
    """
    Computes a hybrid microstructure-trend alpha factor.
    Combines short-term price-VWAP pressure with a longer-term decay-weighted momentum signal,
    scaled by trailing volatility to manage risk and noise.
    """
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    ret = panel["ret"].unstack("secid")

    # 1. Microstructure: Price-VWAP deviation (intraday pressure)
    # Captures mean-reversion potential or execution-driven anomalies.
    price_vwap_dev = (close - vwap) / (vwap + 1e-9)
    
    # 2. Trend: Decay-weighted price momentum (60-day)
    # Adds persistence to the signal by capturing longer-term price directionality.
    trend = DECAYLINEAR(adj_close, 60) / adj_close.shift(60) - 1.0
    
    # 3. Noise Filter: 20-day return volatility
    # Normalizing by volatility prevents high-noise regimes from dominating the factor.
    vol_norm = TS_STD(ret, 20) + 1e-6
    
    # 4. Composite Factor
    # Combine microstructure (mean-reversion) and trend (momentum) components.
    # We weight the microstructure component with a slight negative bias for reversal,
    # and add the trend component to improve signal persistence.
    factor = (-price_vwap_dev + trend) / vol_norm
    
    # 5. Robust Ranking
    # Rank across the cross-section to generate the final alpha signal for the book simulator.
    return RANK(factor)