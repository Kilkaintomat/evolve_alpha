from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    ovn_vol = panel['volume'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: scaled relative to 20-day mean
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum and Lead-Lag Interaction
    # Beta estimated on shorter window to keep up with regime shifts, enhanced by non-linear tail amplification
    beta = REGBETA(ret, mkt, 40)
    resid_ret = ret - (beta.shift(1) * mkt)
    lead_lag = TS_CORR(resid_ret, mkt.shift(1), 40)
    momentum = DECAYLINEAR(resid_ret, 40) * (1.0 + 0.8 * SIGNEDPOWER(RANK(lead_lag), 2))

    # 3. Continuous Liquidity Gate: Direct RANK of Amihud ratio for wider dispersion
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = RANK(amihud / amihud.rolling(40).mean().fillna(method='ffill'))
    liq_gate = 1.0 - amihud_rel

    # 4. Composite Signal Construction: Fused gap and momentum with improved gating
    raw_signal = (0.7 * RANK(momentum) * liq_gate) + (0.3 * gap_alpha)

    # 5. Volatility Regime Gate: Cross-sectional ZSCORE of shorter-window Parkinson range
    # This dampens volatility spikes without the lag of long-term means
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + ZSCORE(parkinson.rolling(20).mean().fillna(method='ffill')))

    # 6. Final Ranking: Reduced EMA smoothing to preserve signal recency while lowering churn
    return RANK(EMA(raw_signal * vol_gate, 5))