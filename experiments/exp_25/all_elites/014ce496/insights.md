# Factor `014ce496` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`73af7c4d`; explore=`79e71138`; inspirations=`deddb5cc`, `29f24b2b`

## Why this mutation
I have combined the liquidity-weighted momentum mechanism with a decay-linear smoothing operator to address the high turnover identified in lineage stats. The transition to a cross-sectional ZSCORE on an exponentially weighted price-volume interaction reduces the signal noise while keeping the microstructure focus.

## Insights used
- turnover_optimization
- mechanism_design
- threshold_tuning

## Concrete changes from the parent
1. **Integrated DECAYLINEAR smoothing on the final composite signal to dampen high-frequency fluctuations.** — High signal turnover (118.9) was a primary fitness drain; smoothing the signal over a 20-bar horizon reduces rank churn and transaction costs without sacrificing the underlying microstructure anomaly.
2. **Replaced simple volume product with a liquidity-adjusted price change using RANK(turnover) to normalize cross-sectional differences.** — Ranking turnover instead of using raw volume levels makes the mechanism more robust to variations in average daily volume across the cross-section, which helps generalize the anomaly.

