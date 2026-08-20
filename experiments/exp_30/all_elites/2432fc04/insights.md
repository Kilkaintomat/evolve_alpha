# Factor `2432fc04` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`ee04f8aa`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
This factor synthesizes a liquidity-adjusted reversal mechanism by combining the Corwin-Schultz microstructure proxy with a turnover-based liquidity filter. By utilizing a 60-bar decay-weighted moving average, we significantly reduce signal churn and execution costs while focusing on persistent microstructure inefficiencies rather than noisy price momentum.

## Insights used
- mechanism_design
- threshold_tuning
- turnover_optimization

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned microstructure reversal signal using a Corwin-Schultz spread proxy normalized by relative turnover.** — Standard volatility factors are often style clones; by weighting the reversal signal with daily turnover, we prioritize liquid securities where price discovery is more efficient and reversal anomalies are cleaner.
2. **Replaced the short-term EMA(20) with a DECAYLINEAR(..., 60) window.** — A longer decay window reduces rank autocorrelation and turnover, which is critical given the high penalty for signal churn in the fitness function.

