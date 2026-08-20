from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, CORR, SHIFT, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and turnover data
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Price-Volume interplay: 60-day decayed correlation between returns and volume
    # This captures liquidity-driven trends.
    price_ret = c.pct_change(fill_method=None)
    pv_corr = DECAYLINEAR(CORR(price_ret, v, 60), 60)

    # 2. Macro conditioning: 40-day FX trend provides a regime-switching sentiment tilt
    # Shortened from 60 to 40 days to capture faster regime changes compared to previous version.
    fx_trend = (fx / SHIFT(fx, 40)) - 1.0
    
    # 3. Volatility adaptation using Parkinson range to adjust for market noise
    # Using range volatility as a risk-parity proxy to dampen signals during turbulent moves.
    vol_adj = (h - l) / (c + 1e-9)
    vol_damp = 1.0 / (1.0 + RANK(vol_adj).rolling(20).mean())

    # 4. Integrate components into a continuous signal
    # Raw signal combines liquidity, macro, and volatility factors.
    raw_signal = pv_corr * fx_trend * vol_damp

    # 5. Temporal smoothing: DECAYLINEAR(25) replaces EMA to improve persistence and reduce churn.
    # This filter horizon is chosen to align with the observed decay in RankIC while reducing daily volatility.
    smoothed_signal = DECAYLINEAR(raw_signal, 25)

    # 6. Cross-sectional normalization for rank-based selection
    # ZSCORE keeps the distribution stable for the downstream long-only book.
    return ZSCORE(smoothed_signal)