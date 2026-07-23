"""Symmetric Liquidity Premium & Volatility-Filtered Trend.

Combines dynamically-scaled Amihud liquidity premium, low turnover premium,
and Parkinson-volatility-filtered price trends to target high-quality,
liquid trend leaders with low profile drawdowns.
"""
from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, TS_MEAN, TS_MIN, TS_MAX, EMA, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary price and turnover metrics
    px = panel["adj_close"].unstack("secid")          # Split-adjusted prices
    high = panel["high"].unstack("secid")              # Intraday high
    low = panel["low"].unstack("secid")                # Intraday low
    turn = panel["turnover"].unstack("secid")          # Turnover ratio
    val = panel["value"].unstack("secid")              # Ruble turnover value
    ret = panel["ret"].unstack("secid")                # Daily total return
    
    # Dynamic Amihud illiquidity: absolute return divided by value scaled by its rolling mean to avoid regime/float bias
    val_smoothed = TS_MEAN(val, 63) + 1.0
    amihud = ret.abs() / (val / val_smoothed + 0.01)
    
    # Smooth both metrics over 45 days (half-quarter) to balance responsiveness and low turnover
    smoothed_turn = TS_MEAN(turn, 45)
    smoothed_amihud = TS_MEAN(amihud, 45)
    
    # Parent 1 sign flip: On MOEX, liquid and high-turnover assets outperform. 
    # We seek assets with high turnover and low Amihud price impact.
    liquidity_signal = RANK(smoothed_turn) - RANK(smoothed_amihud)
    
    # Parkinson Range Volatility: proxy of intraday noise and path quality (over 45 days)
    # log(High / Low) squared is a robust estimator of variance
    range_ratio = LOG(high / (low + 1e-5))
    parkinson_vol = TS_MEAN(range_ratio * range_ratio, 45)
    
    # Price-to-MA Trend Gap (50-day window from Parent 2)
    trend_gap = px / TS_MEAN(px, 50) - 1.0
    
    # Filter the trend: strong price trends with low Parkinson volatility (high path quality)
    quality_trend = RANK(trend_gap) / (RANK(parkinson_vol) + 0.1)
    
    # Combine flipped liquidity premium and path-quality trend signal
    raw_signal = RANK(liquidity_signal) + RANK(quality_trend)
    
    # 10-period EMA to keep annual turnover below 10% and maximize Martin ratio
    factor = EMA(raw_signal, 10)
    
    return factor