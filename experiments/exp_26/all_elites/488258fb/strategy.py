from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid').mean(axis=1)

    # 1. Macro Regime Gate: Shortened to 20 days for faster regime awareness
    fx_vol = (usdrub / usdrub.shift(20) - 1.0).abs().rolling(20).mean()
    bnt_vol = (brent / brent.shift(20) - 1.0).abs().rolling(20).mean()
    macro_gate = 1.0 / (1.0 + RANK(fx_vol + bnt_vol))

    # 2. Microstructure: Decompose overnight vs intraday, plus a gap-fill edge
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    gap_edge = (open_p - low.shift(1)) / (high.shift(1) - low.shift(1) + 1e-9)

    # 3. Enhanced Trend Momentum: 20-day decay-weighted vol-adjusted return
    rel_vol = vol / (TS_MEAN(vol, 60) + 1e-9)
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret * rel_vol, 20)

    # 4. Mechanism Expansion: Liquidity-Beta sensitivity
    # Captures sensitivity of turnover to market shocks
    liq_beta = CORR(rel_vol, mkt.reindex_like(rel_vol), 20)
    
    # 5. Volatility Scaling: Parkinson range gate adjusted to 20-day window
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 6. Synthesis: Blended Alpha with expanded microstructure components
    # ZSCORE components; weighting gap_edge to capture overnight inefficiency
    raw_signal = (0.3 * ZSCORE(trend) + 0.2 * ZSCORE(overnight) - 0.2 * ZSCORE(intraday) + 0.15 * ZSCORE(liq_beta) + 0.15 * ZSCORE(gap_edge)) * vol_gate * macro_gate

    # 7. Smoothing: 10-day EMA to reduce turnover cost (net_pnl impact)
    # The higher smoothing reduces churn and improves long-only book efficiency
    return RANK(EMA(raw_signal, 10))