# Factor `93c59a60` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d494d245`; explore=`924066da`; inspirations=`50543880`, `ac1318de`

## Why this mutation
The current mechanism is suffering from high signal turnover due to noisy VWAP-deviation components. I introduced a structural liquidity filter (Amihud illiquidity) and a smoother 60-day Parkinson volatility scaler to stabilize the ranking, while retaining the beta-residualized return core that showed promise in the lineage.

## Insights used
- High signal turnover (266.4) and low factor autocorrelation (0.089) indicate a very noisy, fast-changing signal.
- The Parkinson volatility scaler is using a short 20-bar lookback, which adds noise to the cross-section. Switch to a 60-bar or 126-bar window to improve robustness and reduce rank churn.
- The current signal lacks a structural liquidity component. Incorporate the Amihud illiquidity factor (abs(ret)/value) to filter out names where price moves are noise rather than institutional execution pressure.

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity filter (abs(ret)/turnover) to prioritize stocks with more reliable price discovery processes.** — High-turnover, low-liquidity price moves are often noise. Filtering by Amihud illiquidity improves the signal quality for the long-only book by avoiding names lacking institutional backing.
2. **Increased the Parkinson range volatility lookback from 20 to 60 bars to reduce signal noise and rank churn.** — Short-term volatility estimates are highly jumpy. A longer lookback provides a more stable denominator for volatility-adjusted factors, directly addressing the low factor autocorrelation identified in the lineage.

