from __future__ import annotations

import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD, TS_MEAN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract wide-format series from panel using appropriate unstacking
    # Use adj_close for consistency and open/vwap/value for liquidity metrics
    adj_close = panel["adj_close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    value = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # 2. Low-beta anomaly component calculated over a quarterly window (63 bars)
    # This remains a robust anchor for downside protection
    beta = REGBETA(ret, mkt, 63)
    low_beta_rank = -ZSCORE(beta)

    # 3. Scale-invariant overnight gap using LOG differences of adjusted close
    # Avoids division by zero / small numbers on penny stocks
    prev_close = SHIFT(adj_close, 1)
    overnight_gap = LOG(open_px) - LOG(prev_close)

    # 4. VWAP-based intraday pressure normalized by 21-day volatility
    # Captures where the average traded price sits relative to the open
    vol = TS_STD(adj_close, 21)
    vwap_pressure = (vwap - open_px) / (vol + 1e-5)

    # 5. Liquidity surge using ruble turnover (value) ratio
    # Fast (10-day) turnover value over slow (63-day) average value highlights institutional interest
    value_surge = TS_MEAN(value, 10) / (TS_MEAN(value, 63) + 1e-5)

    # 6. Combined multi-anomaly signal (additive combination prevents extreme outliers)
    # Combines low-beta, overnight demand, intraday VWAP pressure, and liquidity surges
    price_pressure = ZSCORE(overnight_gap) + ZSCORE(vwap_pressure)
    liquidity_tilt = ZSCORE(value_surge)
    
    combined_signal = ZSCORE(low_beta_rank) + ZSCORE(price_pressure) + 0.5 * ZSCORE(liquidity_tilt)

    # 7. Slow DECAYLINEAR smoothing (63 days) to suppress portfolio churn and hold turnover under 10%
    # Slow signals survive the T+2 settlement friction and transaction fees
    smoothed_signal = DECAYLINEAR(combined_signal, 63)

    # 8. Return final cross-sectional rank of the smoothed signal
    return RANK(smoothed_signal)