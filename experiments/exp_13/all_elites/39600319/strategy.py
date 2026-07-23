"""Symmetric Liquidity Premium.

Synthesizes low speculative turnover with high price-impact (Amihud illiquidity)
to identify neglected, institutionally stable, illiquid champions while penalizing
highly speculative retail-heavy turnover.
"""
from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, TS_MEAN, EMA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required raw metrics
    turn = panel["turnover"].unstack("secid")          # Turnover ratio (volume/shares outstanding)
    val = panel["value"].unstack("secid")              # Ruble value traded
    ret = panel["ret"].unstack("secid")                # Daily total return
    
    # Calculate Amihud illiquidity: absolute daily return divided by daily value traded (in millions to prevent float issues)
    # We add 1.0 to value to avoid division by zero
    amihud = ret.abs() / (val / 1000000.0 + 1.0)
    
    # Smooth both metrics over 63 bars (one calendar quarter) to capture stable liquidity regimes
    smoothed_turn = TS_MEAN(turn, 63)
    smoothed_amihud = TS_MEAN(amihud, 63)
    
    # Cross-sectional ranks of smoothed metrics
    # Low turnover represents a structural premium (high rank for low turnover)
    turn_rank = -RANK(smoothed_turn)
    
    # High Amihud illiquidity represents high price impact/illiquidity premium (high rank for high Amihud)
    amihud_rank = RANK(smoothed_amihud)
    
    # Combine both signals into a single score: we seek low-turnover, high price-impact assets
    raw_signal = turn_rank + amihud_rank
    
    # Apply EMA smoothing on the combined rank to further damp daily turnover churn
    factor = EMA(raw_signal, 10)
    
    return factor