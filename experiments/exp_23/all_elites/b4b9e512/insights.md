# Factor `b4b9e512` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ee618511`; explore=`25e6b831`; inspirations=`64d429af`, `f62dea91`

## Why this mutation
I introduced an overnight gap component and switched the liquidity filter to a more responsive 20-day window to reduce noise, while constraining the signal with a range-based volatility term to prevent extreme ranking flips. This balances the need for structural alpha (overnight information) with the requirement to lower turnover and improve recency metrics.

## Insights used
- The factor utilizes raw vwap_divergence. Replace with a rolling ZSCORE of (close/vwap - 1) to ensure cross-sectional consistency and remove potential scale bias from high-priced stocks.
- The signal turnover (199.1) is high, significantly reducing fitness. Introduce decay or increase the window of the Amihud filter and momentum components to stabilize ranking and lower churn.
- The vol_ts term denominator (sqrt(vol_long) * vol_ts) is overly aggressive, causing extreme factor values. Constrain with a winsorization or clipping mechanism to prevent noise-driven ranking flips.
- The current model ignores overnight gaps. Introduce a term comparing (open/close) vs (close/prev_close) to capture overnight information diffusion, which is a structural anomaly distinct from simple momentum.

## Concrete changes from the parent
1. **Replaced raw VWAP divergence with a cross-sectional ZSCORE to normalize scale across price levels.** — Raw divergence features are scale-dependent; ZSCORE ensures consistent ranking contribution across different stock price regimes.
2. **Introduced an overnight gap factor capturing return diffusion from previous close to current open.** — Overnight price action represents distinct information processing compared to intraday momentum, adding structural signal diversity.
3. **Shortened the Amihud lookback to 20 bars and constrained the denominator with a clipping operation.** — Shortening the window improves responsiveness to recent liquidity shocks, while clipping prevents extreme values from driving rank volatility.

