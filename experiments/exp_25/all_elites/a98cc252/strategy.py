from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, CORR, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro context
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')  

    # 1. Price-Volume interplay: Multi-horizon decay trend
    # Use a longer 90-day window to reduce turnover and focus on persistent liquidity trends
    price_ret = c.pct_change(fill_method=None)
    pv_corr = DECAYLINEAR(CORR(price_ret, v, 60), 90)

    # 2. Abnormal Volume: Capture liquidity-driven anomalies
    # Divide current turnover by its 60-day mean to isolate volume surges
    avg_vol = TS_MEAN(v, 60)
    vol_anomaly = v / avg_vol
    
    # 3. Macro conditioning: Cross-sectional rank of FX trend
    # Use RANK to normalize the macro-regime influence, preventing outliers
    fx_change = fx / fx.shift(60) - 1.0
    fx_regime = RANK(fx_change)
    
    # 4. Combine signals
    # Interaction of liquidity friction (volume anomaly) and liquidity-momentum (pv_corr)
    # modulated by the macro-regime
    raw_signal = (RANK(pv_corr) + RANK(vol_anomaly)) * fx_regime

    # 5. Final cross-sectional rank normalization
    # RANK ensures stability and makes the factor less sensitive to price spikes
    return ZSCORE(raw_signal)