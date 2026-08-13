# Factor `dea21dfb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0e39c4f6`; explore=`6cd84bd7`; inspirations=`76236a91`, `92e952aa`

## Why this mutation
The parent program suffers from excessive turnover and churn. I have introduced a more robust regime-gating mechanism using a longer EMA window and replaced the noisy Corwin-Schultz estimator with a smoothed version to ensure better persistence and lower turnover.

## Insights used
- High signal turnover (261.1) and low autocorr (0.188) indicate excessive churn. Increase smoothing windows (e.g., EMA from 30 to 60-120) to reduce costs and improve net fitness.
- The Corwin-Schultz spread signal is useful but noisy. Use a more robust smoothing for the spread estimator (e.g., replace rolling(60).quantile(0.95) with a 252-day EMA) to stabilize the signal.

## Concrete changes from the parent
1. **Increased signal persistence by extending EMA smoothing windows from 30 to 90 days and replacing quantile-based clipping with long-term EMA-based clipping.** — High churn directly eats into net fitness due to turnover costs. By smoothing the signal and its components over a longer horizon, we prioritize structural anomalies over transient noise, reducing unnecessary trading.
2. **Introduced a volatility-weighted regime filter using 60-day standard deviation to dampen signal exposure during high-volatility market regimes.** — Inconsistent performance often stems from signal failure during volatile market regimes. Dampening exposure dynamically based on realized volatility improves risk-adjusted returns and stabilizes the Martin ratio.

