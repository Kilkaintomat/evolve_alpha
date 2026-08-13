from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_STD, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro context for the signal mechanism
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure friction: Interaction of volatility range and turnover
    # High range relative to turnover indicates illiquidity-driven price impact
    daily_range = (high - low) / (close + 1e-9)
    micro_friction = daily_range * turnover

    # 2. Reversal logic targeting microstructure anomalies
    # We use a 3-day mean reversal as a base for identifying short-term overextensions
    reversal = -1.0 * ret.rolling(3).mean()

    # 3. Combine friction with reversal to capture liquidity-validated reversion
    # Scaling reversal by friction highlights names where price moves are likely reversible
    raw_alpha = reversal * RANK(micro_friction)

    # 4. Volatility-adjustment to normalize alpha for idiosyncratic risk
    # 5-day window aligns with the microstructure signal horizon
    vol = TS_STD(ret, 5)
    scaled_alpha = raw_alpha / (vol + 1e-9)

    # 5. Macro-regime filter using USDRUB trend
    # This stabilizes the factor across different regimes by tagging the signal with the FX trend
    macro_filter = SIGN(DELTA(usdrub, 20))
    filtered_alpha = scaled_alpha * macro_filter

    # 6. Apply decay to reduce turnover while maintaining signal persistence
    # A 5-bar decay is chosen to optimize the balance between signal decay and transaction costs
    final_alpha = DECAYLINEAR(filtered_alpha, 5)

    # 7. Final ranking ensures cross-sectional, beta-neutral-friendly output
    return RANK(final_alpha)