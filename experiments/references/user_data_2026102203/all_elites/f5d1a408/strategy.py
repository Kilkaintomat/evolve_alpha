from helper import *

def entrypoint(panel):
    """
    Mechanism: Price-Volume Interplay (VWAP Pressure).
    We measure the deviation of the closing price from the VWAP.
    A positive deviation (close > vwap) suggests recent upward buying pressure.
    We rank this cross-sectionally to capture relative strength vs microstructure.
    """
    # 1. Extract raw series and unstack to wide format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 2. Calculate the price pressure: (close / vwap) - 1
    # This measures the 'premium' or 'discount' of the close relative to the day's average trade price.
    # Using 1-day value as proxy for immediate micro-structure pressure.
    pressure = (close / vwap) - 1
    
    # 3. Apply rolling median turnover filter for robustness
    # Median turnover over 20 bars determines liquidity quality
    liq_filter = value.rolling(20, min_periods=10).median()
    
    # 4. We want to identify names that have high price pressure relative to their liquidity.
    # The factor is the product of the pressure and the log of liquidity, 
    # capturing 'meaningful' price moves that are supported by volume.
    factor = pressure * LOG(liq_filter + 1)
    
    # 5. Return the factor to be ranked cross-sectionally
    # The harness will perform the cross-sectional ranking.
    return factor