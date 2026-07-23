from __future__ import annotations

import pandas as pd

from helper import RANK, ZSCORE, SIGN, DELTA, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract price, raw range indicators, and ruble turnover fields
    px = panel["adj_close"].unstack("secid")          # split/dividend adjusted price
    o = panel["open"].unstack("secid")                 # raw open
    c = panel["close"].unstack("secid")                # raw close
    val = panel["value"].unstack("secid")              # ruble value turnover on the bar

    # 2. Ruble-denominated value surge normalized cross-sectionally
    # Comparing short-term flow (5 days) against medium-term baseline (63 days)
    # Normalizing via ZSCORE ensures outliers with extreme volume do not dominate the signal
    raw_val_surge = TS_MEAN(val, 5) / (TS_MEAN(val, 63) + 1e-8)
    norm_val_surge = ZSCORE(raw_val_surge)

    # 3. Robust Trend Classifier
    # Captures the sign of the 10-day price trajectory to identify positive/negative flow direction
    trend_sign = SIGN(DELTA(px, 10))
    signed_surge = trend_sign * norm_val_surge

    # 4. Volatility-Stabilized Price Pressure (Overnight & Intraday combination)
    # Overnight gap captures international context and pre-market sentiment
    prev_c = SHIFT(c, 1)
    overnight_gap = (o - prev_c) / (prev_c + 1e-5)

    # Intraday pressure uses a 21-day rolling volatility denominator instead of raw high-low range
    # This protects againstDivisionByZero and stabilizes the signal in low-volatility regimes
    vol_21 = TS_STD(c, 21) + 1e-5
    intraday_press = (c - o) / vol_21

    # Combine price pressure components via cross-sectional ZSCORE addition
    price_pressure = ZSCORE(overnight_gap) + ZSCORE(intraday_press)

    # 5. Combine the Volume-Flow and Price-Pressure indicators
    # Addition provides a stable, multi-faceted alpha signal with low structural correlation
    combined_signal = ZSCORE(signed_surge) + ZSCORE(price_pressure)

    # 6. Ultra-slow Decay Filter (63-day linear decay)
    # Reduces turnover significantly to avoid high transaction costs and survive the T+2 execution delay
    smoothed_factor = DECAYLINEAR(combined_signal, 63)

    # 7. Cross-sectional ranking to output long-only weights
    return RANK(smoothed_factor)