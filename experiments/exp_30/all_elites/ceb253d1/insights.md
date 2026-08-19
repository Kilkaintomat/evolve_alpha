# Factor `ceb253d1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`82579af3`; explore=`0ab675f1`; inspirations=`f409f5c4`, `130b06e1`

## Why this mutation
I am combining the structural robustness of the price-based momentum from the high-fitness parent with the liquidity-sensitive microstructure features suggested by the exploration archetype. This hybrid approach uses a smoothed, volatility-adjusted price momentum metric and incorporates a liquidity-based penalty to enhance alpha signal persistence and reduce turnover.

## Insights used
- turnover_reduction
- strategy_mutation
- mechanism_replacement
- policy_bias

## Concrete changes from the parent
1. **Replaced binary price gap logic with a continuous, volatility-adjusted momentum metric using ZSCORE.** — Binary logic (0/1) loses tail information and creates high-churn, noisy signals; continuous ZSCORE improves rank separation and allows for smoother, more persistent portfolio weights.
2. **Incorporated an Amihud-style liquidity proxy using the ratio of absolute returns to dollar volume.** — This liquidity adjustment penalizes assets that exhibit high price volatility per unit of volume, helping to identify more stable, structurally sound assets and reducing the reliance on pure price momentum.

