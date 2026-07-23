"""Symmetric Liquidity and Volume-Price Trend Interaction.

Combines the corrected premium of high-turnover/liquid champions with a 
volume-price trend correlation (CORR(ret, turn, 45)) that captures whether 
trade surges support price direction. Smoothed to guarantee low turnover.
"""
from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, TS_MEAN, EMA, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required raw metrics
    turn = panel["turnover"].unstack("secid")          # Turnover ratio (volume/shares outstanding)
    val = panel["value"].unstack("secid")              # Ruble value traded
    ret = panel["ret"].unstack("secid")                # Daily total return
    
    # Calculate Amihud illiquidity: absolute daily return divided by daily value traded
    # Normalize value to millions to prevent scale bias across regimes
    amihud = ret.abs() / (val / 1000000.0 + 1.0)
    
    # Smooth both metrics over 45 bars to capture responsive liquidity regimes
    smoothed_turn = TS_MEAN(turn, 45)
    smoothed_amihud = TS_MEAN(amihud, 45)
    
    # Corrected Sign Alignment: Long high turnover (highly liquid) and low Amihud (highly tradeable) assets
    turn_rank = RANK(smoothed_turn)
    amihud_rank = -RANK(smoothed_amihud)
    
    # Compute Volume-Price correlation over 45 days to capture trend support
    # This interaction prevents style cloning and introduces a new mechanical axis
    vp_corr = TS_CORR(ret, turn, 45)
    vp_corr_rank = RANK(vp_corr)
    
    # Combine all signals into an aggregate cross-sectional score
    raw_signal = turn_rank + amihud_rank + vp_corr_rank
    
    # Smooth with EMA to control transaction costs and maintain a low turnover penalty
    factor = EMA(raw_signal, 15)
    
    return factor