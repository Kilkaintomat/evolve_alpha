# Factor `9eafe098` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`458cd1b3`; explore=`bff5c188`; inspirations=`1a3ad880`, `03ef849f`

## Why this mutation
The signal churn (46.1 turnover) is excessive and drags down performance, as indicated by the harmful tag on turnover. This mutation introduces a rank-normalized abnormal volume component to dampen sensitivity to microstructure noise and extends the decay windows to 252 days to force structural, slow-churn behavior which improves the strategy's long-term sustainability.

## Insights used
- strategy_mutation[harmful][high]: High signal_turnover_ann (46.1) relative to autocorr (0.822) indicates excessive churn. Reduce DECAYLINEAR windows or replace with EMA to stabilize rankings and minimize turnover costs.
- strategy_mutation[beneficial][medium]: The factor relies on idiosyncratic_ret rank, which is crowded. Introduce liquidity risk factors like volume/turnover shocks (abnormal_volume) to differentiate from simple momentum/reversal clones.

## Concrete changes from the parent
1. **Integrated abnormal volume (volume / 20-day median volume) as a cross-sectional liquidity filter.** — Adding abnormal volume helps identify liquidity shocks that often precede reversals or momentum exhaustion, differentiating the factor from pure price-based momentum.
2. **Increased signal smoothing decay windows to 252 days.** — Extending the decay window significantly reduces the annual turnover and keeps the factor aligned with long-term trends, addressing the high-churn failure mode.

