# Factor `26d0c5af` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3adc06e7`; explore=`df9d7a7d`; inspirations=`b1dcc58a`, `90b6f0ab`

## Why this mutation
I am introducing a multi-scale decomposition of overnight and intraday anomalies while aggressively dampening the turnover that plagued the previous high-turnover child. By replacing multiplicative combinations with a ranked additive structure, I minimize noise amplification and ensure the ranking remains robust.

## Insights used
- signal_turnover_optimization (harmful)
- threshold_tuning (beneficial)
- strategy_mutation (beneficial)

## Concrete changes from the parent
1. **Shifted to additive signal combination and replaced ZSCORE with RANK to improve stability.** — Multiplicative combinations often amplify noise during high-volatility regimes. Switching to additive rank-based components ensures the final factor is bounded and less sensitive to outliers, which reduces unnecessary position reshuffling.
2. **Introduced a 60-day decay window for signal smoothing to replace the overly-reactive 20-day window.** — The previous configuration suffered from excessive turnover (281.4). By increasing the decay, we move toward a more sustainable churn level while keeping the structural advantage of the overnight gap mechanism.
3. **Added Parkinson range volatility scaling to the gap signal.** — Overnight gaps are often noise-dominated; scaling them by the daily range provides a measure of 'conviction' or 'range-normalized surprise', which helps differentiate meaningful overnight information from random volatility.

