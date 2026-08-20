from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MAX, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns for efficient cross-sectional computation
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    usdrub = panel['usdrub'].groupby(level='begin').first()

    # Amihud-style illiquidity: price impact per ruble turnover
    # Captures genuine microstructure friction
    amihud = ret.abs() / (val + 1e-6)
    
    # Parkinson volatility (H/L) to normalize the illiquidity measure
    # Prevents outlier illiquidity spikes during extreme volatility
    parkinson = (hi / (lo + 1e-6)).rolling(20).mean()
    illiquidity_norm = amihud / (parkinson + 1e-6)

    # Distance to 252-bar high as a structural momentum-reversal anchor
    # Helps orient liquidity friction within a broader trend context
    dist_to_high = c / TS_MAX(hi, 252)

    # FX trend interaction: 60-bar trend in USDRUB
    # Scales the liquidity signal based on macro-regime shifts
    fx_trend = usdrub.pct_change(60)

    # Composite Alpha: Combine microstructure friction with mean-reversion anchor
    # Multiplied by FX trend to allow for regime-contingent responses
    raw_signal = -1.0 * (illiquidity_norm + dist_to_high).mul(fx_trend, axis=0)

    # Extended DECAYLINEAR smoothing (150 bars) to ensure signal persistence
    # Significantly lowers turnover compared to the original 30-bar EMA
    smoothed_signal = DECAYLINEAR(raw_signal, 150)

    # Rank normalization ensures stable, cross-sectional portfolio construction
    return ZSCORE(smoothed_signal)