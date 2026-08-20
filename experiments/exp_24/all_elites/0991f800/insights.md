# Factor `0991f800` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2313b27b`; explore=`19b26c59`; inspirations=`1a3ad880`, `b965ddc5`

## Why this mutation
I am integrating a high-frequency volatility penalty to address the poor drawdown consistency (Martin_recency) while simultaneously increasing the DECAYLINEAR smoothing window to push the factor autocorrelation closer to the 0.9 target. By isolating the overnight gap and combining it with a faster 20-bar volatility scaler, I expect to improve the recency-weighted RankICIR and reduce signal noise in volatile regimes.

## Insights used
- turnover_optimization
- risk_management
- mechanism_expansion

## Concrete changes from the parent
1. **Increased smoothing windows from 120/240 to 180/360 using DECAYLINEAR to improve autocorrelation and reduce turnover costs.** — The current factor autocorrelation is below the 0.9 target. Extending the decay windows forces a slower, more persistent signal which reduces turnover-related fitness drag.
2. **Added a 20-bar realized volatility scaler to the final signal calculation.** — Replacing or augmenting slow 252-day vol-adjustment with a 20-bar realized volatility component provides immediate protection against sudden volatility spikes, addressing the poor Martin_recency metric.
3. **Decoupled the overnight gap component for additive signal synthesis.** — Isolating the gap strategy allows it to contribute its unique informational alpha independently, preventing it from being washed out by slower trend-following components.

