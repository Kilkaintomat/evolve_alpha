from helper import *

def entrypoint(panel):
    # Extract pricing and volume data for microstructure and liquidity analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure pressure: Deviation of closing price from VWAP.
    # Captures temporary liquidity-driven selling pressure or accumulation.
    # Using a 1e-9 epsilon for numerical stability.
    price_vwap_dev = (close - vwap) / (vwap + 1e-9)
    
    # 2. Signal smoothing: Use EWMA to enforce a ~40-day information horizon (alpha=0.025).
    # This reduces signal churn (autocorr mitigation) and regularizer drag.
    smoothed_alpha = price_vwap_dev.ewm(alpha=0.025, adjust=False).mean()
    
    # 3. Liquidity interaction: Scale alpha by current turnover vs 60-day median.
    # This prioritizes names with sustained, higher-than-normal liquidity,
    # which reduces slippage and improves the signal reliability for a long-only book.
    med_turnover = turnover.rolling(60, min_periods=30).median()
    liquidity_weight = turnover / (med_turnover + 1e-9)
    
    # 4. Final factor construction: Rank alpha normalized by liquidity strength.
    # The factor is designed to be slow-moving to minimize turnover costs.
    # We return the raw (pre-rank) matrix to be processed by the harness.
    factor = smoothed_alpha * liquidity_weight
    
    # Return the factor; NaNs are handled by the harness during cross-sectional ranking.
    return factor