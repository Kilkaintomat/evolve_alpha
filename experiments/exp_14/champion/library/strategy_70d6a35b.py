from __future__ import annotations

import pandas as pd

from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD, EMA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, vwap, and volume metrics
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # 2. VWAP-to-Close pressure normalized by rolling price volatility
    # This captures intraday institutional execution pressure without raw price scale bias
    vol = TS_STD(c, 21)
    vwap_pressure = (c - vwap) / (vol + 1e-5)

    # 3. Overnight GAP normalized by volatility instead of absolute price
    prev_c = SHIFT(c, 1)
    overnight_gap = (o - prev_c) / (vol + 1e-5)

    # 4. Liquidity-weighted trend acceleration
    # High-turnover stocks with positive intraday pressure indicate clean institutional demand
    turnover_norm = ZSCORE(EMA(turnover, 10))
    liquidity_signal = ZSCORE(vwap_pressure + overnight_gap) * ZSCORE(turnover_norm)

    # 5. Additive combination of the raw price pressure and liquidity-weighted flow
    # This maintains independent signal paths to reduce drawdowns and keep style correlation low
    combined_signal = ZSCORE(vwap_pressure) + ZSCORE(overnight_gap) + ZSCORE(liquidity_signal)

    # 6. Apply a long DECAYLINEAR filter (63 days) to maintain extremely low annual turnover
    # Slow rankings are highly protected against the T+2 execution delay and transaction costs
    smoothed_signal = DECAYLINEAR(combined_signal, 63)

    return RANK(smoothed_signal)