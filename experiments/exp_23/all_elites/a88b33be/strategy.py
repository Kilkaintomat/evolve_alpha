from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
    # Using rolling 60-day window to maintain adaptive regime sensitivity
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Microstructure: Combined VWAP divergence and overnight gap
    # Captures both intraday pressure and overnight information diffusion
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    gap = (close / open_p.shift(1)) - 1.0
    micro_signal = vwap_div + 0.5 * gap

    # 3. Residual Momentum: Longer 210-day decay to improve persistence
    # Reduces sensitivity to short-term noise and lowers annual turnover costs
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 210)

    # 4. Volatility Scaling: Dampen exposure during high idiosyncratic volatility
    # Improves consistency and Martin ratio by reducing signal weight in turbulent regimes
    v_scale = 1.0 / (TS_STD(resid_ret, 60) + 1e-6)

    # 5. Composite Alpha Construction
    # Momentum-led signal with microstructure refinement, weighted by macro and vol
    raw_signal = (momentum - 0.1 * micro_signal) * regime_adj * v_scale

    # 6. Final cross-sectional ranking
    # Normalizing via rank ensures priority is given to the most consistent signals
    return RANK(raw_signal)