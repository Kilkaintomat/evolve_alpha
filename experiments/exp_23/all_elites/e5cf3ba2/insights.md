# Factor `e5cf3ba2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1a81f1b3`; explore=`9ac28948`; inspirations=`f39c5d53`, `52d43b58`

## Why this mutation
The signal turnover is currently too high. I will introduce a rank-based turnover constraint and switch to a more responsive relative-volume-based microstructure penalty to improve the signal-to-noise ratio and stabilize the factor, addressing the excessive turnover reported in lineages.

## Insights used
- [strategy_mutation][harmful][high]: High turnover (97.1) penalizes fitness; factor_autocorr_raw is 0.871, below the 0.9 threshold. Increase EMA window in step 8 or add a Rank-based turnover constraint to force slow, persistent signal evolution.
- [strategy_mutation][beneficial][medium]: The price_imb penalty (step 6) uses RANK(val). Since rank_ic=0.0339 is modest, replace raw volume with relative volume (val / moving average) to better capture institutional flow shocks vs. structural liquidity.

## Concrete changes from the parent
1. **Implemented a relative volume-based microstructure penalty and increased smoothing window to lower turnover.** — Replacing raw volume with relative volume (val / moving average) better isolates institutional liquidity shocks. Increasing the EMA window ensures that the signal evolution is persistent, lowering turnover-related penalties.

