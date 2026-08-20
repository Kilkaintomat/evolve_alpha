from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    o = panel['open'].unstack('secid')
    value = panel['value'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic component: 252-day beta to isolate alpha
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Rank-normalized Corwin-Schultz spread
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = RANK(hl_ratio.rolling(60).mean())

    # 3. Liquidity Risk: Amihud's ratio normalized by median turnover
    # Defines an explicit liquidity risk penalty to punish illiquid names
    amihud = (ret.abs() / (value + 1e-9))
    tr_med = tr.rolling(60).median() + 1e-9
    liq_penalty = RANK(amihud / (tr_med + 1e-9))

    # 4. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)

    # 5. Overnight Alpha: Information diffusion in open gaps (mean reversion)
    gap = np.log(o / (c.shift(1) + 1e-9))

    # 6. Sigmoidal Regime Filter: Stabilize signals using tanh to prevent linear overshooting
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_std = TS_STD(mkt_ret, 60) + 1e-9
    regime_score = (mkt_ema_fast / mkt_std)
    regime_mask = np.tanh(regime_score) 

    # 7. Alpha Construction: Rank-blending of components to ensure uniform influence
    raw_signal = (-0.3 * cs_spread + 0.2 * RANK(trend_consistency) + 0.3 * RANK(idiosyncratic_ret) - 0.2 * liq_penalty)
    gap_signal = RANK(gap)

    # 8. Optimized Blending: Increased decay windows to 200/60 to stabilize turnover
    sig_core = DECAYLINEAR(raw_signal, 200)
    sig_gap = DECAYLINEAR(gap_signal, 60)
    smoothed_signal = 0.7 * sig_core + 0.3 * sig_gap
    
    # Apply sigmoidal mask to dampen signal during extreme volatility
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)