from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Beta-residualization to isolate idiosyncratic alpha
    # 250-bar window ensures beta stability across long regimes
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Microstructure components: capture sentiment and liquidity discrepancies
    # Overnight gap reversal targets sentiment overreaction
    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
    # Intraday pressure uses execution-linked deviation from vwap
    intraday_pressure = (c - v) / (v + 1e-6)
    
    # Parkinson volatility as a regime filter
    # Captures price dispersion to dampen signals during high-instability periods
    parkinson_vol = (h / (l + 1e-6)).rolling(60).mean()
    vol_regime_filter = 1 / (1 + TS_RANK(parkinson_vol, 60))
    
    # Raw alpha combines idiosyncratic residuals and microstructure indicators
    # Weightings focus on mean reversion signals
    raw_alpha = resi_ret - (0.4 * overnight_ret) - (0.5 * intraday_pressure)
    
    # Apply regime-based conditioning to emphasize low-volatility stability
    conditioned_alpha = raw_alpha * vol_regime_filter
    
    # Smooth with 25-bar DECAYLINEAR to improve agility and reduce turnover costs
    # This balances the need for signal persistence with the cost of execution
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 25)
    
    # Cross-sectional normalization for a robust relative ranking
    return ZSCORE(smoothed_alpha)