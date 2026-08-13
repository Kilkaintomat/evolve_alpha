# Factor `ae10a3b0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e0bb385b`; explore=`c79326ef`; inspirations=`9377f032`, `e28456c9`

## Why this mutation
The current model suffers from extreme signal inertia (autocorr 0.974) due to excessive smoothing, which masks alpha decay and leads to poor recency performance. I am injecting responsive intraday information (open/close gap) and reducing the EMA window to increase agility, while tempering the signal with a volatility-aware ZSCORE to maintain cross-sectional stability.

## Insights used
- The factor is too slow (autocorr 0.974). EMA(30) is effectively locking the signal state. Reduce EMA window to 5-10 to increase agility and reduce decay horizon.
- Incorporate intraday gap behavior (open-to-close vs close-to-open) as a separate signal component to distinguish overnight risk from intraday momentum.

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 30 to 5 to increase signal responsiveness and reduce rank autocorrelation.** — High autocorrelation indicates the signal is stale. By shortening the smoothing window, we allow the factor to react faster to recent market regime shifts, improving recency-weighted IC metrics.
2. **Incorporated an overnight gap component (open-to-close vs close-to-open) to differentiate overnight risk from intraday momentum trends.** — Overnight price action often contains distinct risk/alpha signals compared to intraday trading; explicitly modeling this gap adds a new, independent mechanism to the factor architecture.

