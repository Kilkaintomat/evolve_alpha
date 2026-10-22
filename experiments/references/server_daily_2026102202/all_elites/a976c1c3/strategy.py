from helper import *

def entrypoint(panel):
    # Extract pricing components for microstructure and gap analysis
    close = panel["close"].unstack("secid")
    open_p = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    
    # 1. Microstructure: Intraday price-VWAP deviation captures liquidity-driven mean reversion.
    # Range-based normalization (high-low) stabilizes the signal across regimes.
    range_val = (high - low).replace(0, 1e-6)
    intraday_dev = (close - vwap) / range_val
    
    # 2. Sentiment: Overnight gap (Open/Close) captures sentiment persistence.
    # Mean reversion implies fading the overnight gap.
    overnight_gap = (open_p - close.shift(1)) / close.shift(1)
    
    # 3. Path Quality: Distance to 252-day high provides a trend-following anchor.
    # Higher distance implies a potential exhaustion point for mean reversion.
    dist_to_high = close / close.rolling(252, min_periods=60).max()
    
    # 4. Composite signal formulation:
    # Combine intraday mean reversion, overnight gap fade, and trend-anchor.
    # Flipped sign to align with positive RankIC expectations.
    raw_signal = -(intraday_dev + overnight_gap) * dist_to_high
    
    # 5. Smoothing and Regularization:
    # High-span EMA (120 days) minimizes turnover regularizer impact.
    # ZSCORE ensures cross-sectional stability and neutralizes absolute scale effects.
    smoothed = raw_signal.ewm(span=120, adjust=False).mean()
    factor = ZSCORE(smoothed)
    
    return factor