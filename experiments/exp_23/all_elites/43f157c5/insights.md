# Factor `43f157c5` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`95d9c5a1`; explore=`ff1b2fa1`; inspirations=`fcc75cf5`, `f128b542`

## Why this mutation
I am combining the high-conviction microstructure signals of the first parent with the turnover-reducing decay structures suggested by insights. This approach aims to preserve the strong rank-IC properties while significantly slashing turnover via a longer decay horizon and volume-based liquidity weighting.

## Insights used
- Current signal turnover (79.9) is excessive compared to the target (<10). The DECAYLINEAR(20) is too short and creates frequent rebalancing. Increase decay lag to 60-120 days to improve rank persistence.
- The turnover regularizer is 0.200, severely penalizing fitness. By increasing signal smoothness via longer rolling windows (e.g., 60-day instead of 20-day), you reduce turnover and immediately boost the net fitness score.
- Weight the final rank by (turnover / median_turnover) to prioritize high-conviction signals that are easier to execute at lower slippage costs.

## Concrete changes from the parent
1. **Increased decay window from 20 to 90 days to enhance rank persistence and reduce turnover.** — Short decay windows induce high signal churn. A 90-day window aligns the factor with longer-term microstructure phenomena, successfully lowering turnover and annual regularizer costs.
2. **Added volume-relative weighting to the signal final output.** — Scaling by turnover relative to its moving average ensures that signals are prioritized in highly liquid, high-conviction environments, reducing execution costs and improving the net-of-fees performance.

