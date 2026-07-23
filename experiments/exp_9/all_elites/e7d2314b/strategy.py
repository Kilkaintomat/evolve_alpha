from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, SHIFT, REGBETA, TS_SUM, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary columns for cross-sectional operations
    vwap = panel["vwap"].unstack("secid")  # Volume-weighted average price
    volume = panel["volume"].unstack("secid")  # Volumes in shares
    ret = panel["ret"].unstack("secid") # Daily total return
    mkt_ret = panel["mkt_ret"].unstack("secid") # IMOEX daily return

    # Factor 1: Volume-Weighted VWAP Delta (corrected sign and smoothed)
    # Calculate the daily change in VWAP, multiplied by volume
    # This captures the 'force' behind price movements, giving more weight to high-volume days.
    vwap_delta_weighted = (vwap - SHIFT(vwap, 1)) * volume

    # Smooth the volume-weighted VWAP delta using an Exponential Moving Average (EMA)
    # A 20-day EMA helps to filter out short-term noise and identify a more stable trend
    # This addresses the need for a more robust signal than simple daily changes.
    smoothed_vwap_delta = EMA(vwap_delta_weighted, 20) # Increased EMA window to 20 for smoother signal

    # The original factor's hypothesis (negative delta is bullish) led to poor performance.
    # We now assume that a positive smoothed volume-weighted price change is a bullish signal.
    # Higher values will now mean stronger accumulation/upward pressure.
    # Normalize by ZSCORE after ranking for better combination with other factors.
    factor1 = ZSCORE(RANK(smoothed_vwap_delta))

    # Factor 2: Market-Residualized Momentum (Long-Term Momentum minus Short-Term Reversal)
    # Calculate beta to the market using a 252-day window (approx 1 year)
    beta = REGBETA(ret, mkt_ret, 252)
    
    # Residualize daily returns by subtracting beta * market_return
    # Shift beta by 1 to prevent look-ahead bias, as beta should be known from previous day.
    residual_returns = ret - SHIFT(beta, 1) * mkt_ret

    # Calculate long-term residual momentum (42 days) minus short-term residual reversal (10 days).
    # This captures a robust momentum signal that is net of short-term mean reversion.
    residual_momentum = TS_SUM(residual_returns, 42) - TS_SUM(residual_returns, 10)

    # Rank and Z-score the market-residualized momentum cross-sectionally
    # This ensures a comparable distribution across securities and better factor combination.
    factor2 = ZSCORE(RANK(residual_momentum))

    # Combine the two factors using a simple average
    # Blending different alpha sources can improve robustness and overall predictiveness.
    # Both factors are already ranked/Z-scored, so a simple sum effectively combines their signals.
    combined_factor = factor1 + factor2

    # Final cross-sectional ranking to produce the alpha factor
    # Applying final Rank to ensure output is a valid cross-sectional ranking with consistent distribution.
    return RANK(combined_factor)