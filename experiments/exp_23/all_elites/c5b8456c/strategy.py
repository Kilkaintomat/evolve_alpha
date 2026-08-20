from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Overnight Mean-Reversion Alpha
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Liquidity-Validated Momentum: Residual momentum filtered by trend quality
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum_base = DECAYLINEAR(resid_ret, 60)
    trend_quality = RSQUARE_T(resid_ret, 60)
    momentum = momentum_base * RANK(trend_quality)

    # 3. Liquidity Pressure: Volume-Price Correlation to capture institutional flow
    # Captured as an underexplored mechanism to improve selection_pnl
    vp_corr = CORR(ret, vol, 20)

    # 4. Liquidity & Volatility Gates
    # Softened gate intensity to 3.0 for better coverage and smoothing
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))

    # Macro-regime adjustment for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 5. Combined Alpha construction
    # Applying weighted signals and capturing price-volume interplay
    raw_signal = (0.4 * RANK(momentum) * liq_gate * regime_adj) + 0.3 * gap_alpha + 0.3 * RANK(vp_corr)

    # 6. Parkinson Regime Gate to filter extreme volatility regimes
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Reduced smoothing window (15-bar) to lower autocorrelation
    # Final output as cross-sectional rank for stability
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 15))