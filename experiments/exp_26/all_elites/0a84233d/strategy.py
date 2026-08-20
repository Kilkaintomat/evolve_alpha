from __future__ import annotations
import pandas as pd
from helper import RSQUARE_T, ZSCORE, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Trend Quality: Capture persistence in price action over a 20-bar window
    # RSQUARE_T indicates the linear fit of price over time; 20 bars is more responsive than 30.
    trend_quality = RSQUARE_T(c, 20)

    # 2. Volume-Price Interaction: Identify liquid conviction
    # Stocks where volume and returns correlate indicate institutional flow.
    # We use a 20-day rolling correlation to keep the signal fresh.
    vol_price_int = c.rolling(20).corr(v)

    # 3. Liquidity Adjustment: Scale by relative volume to prioritize high-conviction trades
    # This helps avoid illiquid names that move on noise.
    avg_v = TS_MEAN(v, 60)
    rel_v = v / (avg_v + 1e-9)

    # 4. Composite signal generation
    # Multiply trend quality with volume-price correlation to ensure the trend is volume-supported.
    # Smooth the raw signal to reduce noise-induced churn.
    raw_signal = trend_quality * vol_price_int * rel_v
    smoothed_signal = EMA(raw_signal, span=10)

    # 5. Cross-sectional normalization: Robustify ranking against outliers
    # ZSCORE forces the dispersion to be consistent, stabilizing the beta-neutral book.
    return ZSCORE(smoothed_signal)