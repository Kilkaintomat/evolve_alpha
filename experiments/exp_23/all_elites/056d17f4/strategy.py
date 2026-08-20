from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Capture overnight microstructure mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Institutional Flow: Volume-Price relationship
    # Capture liquidity-driven price pressure using 20-day rank correlation
    vol_price_corr = CORR(ret, val, 20)
    
    # 3. Residual momentum with R^2-based path quality filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum_base = DECAYLINEAR(resid_ret, 60)
    trend_quality = RSQUARE_T(resid_ret, 60)
    momentum = momentum_base * RANK(trend_quality)

    # 4. Macro-regime adjustment for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 5. Amihud liquidity gate with softened intensity (2.5) to avoid cliff effects
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(2.5 * (amihud_rel - 1.0)))

    # 6. Combined signal construction
    # Blend momentum, gap alpha, and the new volume-price pressure signal
    raw_signal = (RANK(momentum) * liq_gate * regime_adj) + 0.3 * gap_alpha - 0.2 * RANK(vol_price_corr)

    # 7. Robust regime gate: 252-day log-volatility decay for stability
    log_vol = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = EMA(log_vol, 252)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy))

    # 8. Use 21-bar DECAYLINEAR to maintain persistent ranking and reduce churn
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 21))