# Factor `f03ae666` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`202d22cd`; explore=`e29e74cc`; inspirations=`ee1e5806`, `4aa1dbba`

## Why this mutation
I am introducing a VWAP-divergence mechanism to capture intraday execution pressure, replacing the noisy Amihud interaction. I am also reducing the smoothing windows from 504/756 to 252/378 to address the turnover penalty while maintaining signal stability, aiming to improve the Martin ratio by capturing faster regime shifts.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the noisy Amihud interaction with a VWAP-divergence measure defined as (close / vwap - 1).** — VWAP-divergence directly measures intraday execution pressure rather than relying on noisy liquidity proxies; this provides a cleaner signal for microstructure-based anomalies.
2. **Reduced recursive smoothing windows from [504, 756] to [252, 378].** — Long smoothing windows were causing excessive lag and contributing to low responsiveness; shorter windows better align with the recency-weighted fitness metric and reduce harmful churn by improving signal freshness.

