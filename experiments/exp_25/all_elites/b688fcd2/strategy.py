from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, CORR, SHIFT, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for price-volume, liquidity, and macro regimes
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Price-Volume interplay: 60-day decayed correlation between returns and volume
    # Captures liquidity-driven trends; DECAYLINEAR maintains structural persistence
    price_ret = c.pct_change(fill_method=None)
    pv_corr = DECAYLINEAR(CORR(price_ret, v, 60), 60)

    # 2. Faster Macro conditioning: 20-day FX trend catches regime shifts more effectively
    fx_trend = (fx / SHIFT(fx, 20)) - 1.0
    
    # 3. Volatility adaptation: Use Parkinson-like range to adjust the signal for market noise
    # High volatility suggests lower information persistence; scale using a rank-aware dampener
    vol_adj = (h - l) / (c + 1e-9)
    vol_damp = 1.0 / (1.0 + RANK(vol_adj).rolling(20).mean())

    # 4. Integrate components into a continuous signal
    # Multiplicative interaction captures regime-conditioned liquidity trends
    raw_signal = pv_corr * fx_trend * vol_damp

    # 5. Temporal smoothing: Increased EMA span (20) reduces signal churn and turnover penalty
    # A 20-day span balances information retention with signal stability for T+1 execution
    smoothed_signal = EMA(raw_signal, span=20)

    # 6. Cross-sectional normalization
    # ZSCORE forces the output into a stationary distribution for the long-only book
    return ZSCORE(smoothed_signal)