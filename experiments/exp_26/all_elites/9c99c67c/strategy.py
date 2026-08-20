from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Trend Momentum: 252-day decay for long-horizon persistence
    vol_conviction = EMA(vol, 252) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Decomposed Gap signal: Isolating overnight vs intraday sentiment
    # Using ZSCORE for robust cross-sectional balancing
    overnight = (open_p / close_prev) - 1.0
    intraday = (close / open_p) - 1.0
    gap_signal = ZSCORE(overnight - intraday)

    # 3. Macro Regime Conditioning: Dampen signals during FX or Oil volatility spikes
    # Prevents trading during regime shifts where momentum often breaks down
    usd_v = usdrub.pct_change().rolling(60).std()
    oil_v = brent.pct_change().rolling(60).std()
    macro_gate = 1.0 - RANK(usd_v + oil_v)

    # 4. Liquidity/Volatility Gate: Smoother linear decay replacing power-gating
    # This preserves more of the universe while filtering extreme idiosyncratic risk
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    liq_ratio = turnover / (TS_MEAN(turnover, 252) + 1e-9)
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) * (1.0 / (liq_ratio + 1e-9)))

    # 5. Signal Synthesis: Combined components with macro-dampening
    # ZSCORE ensures robust cross-sectional alignment for B2-projection
    raw_signal = (0.5 * ZSCORE(trend) + 0.3 * gap_signal) * vol_liq_gate * macro_gate

    # 6. Final Ranking for Beta-Neutral book execution
    return RANK(raw_signal)