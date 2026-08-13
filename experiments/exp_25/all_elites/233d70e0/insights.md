# Factor `233d70e0` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a98cc252`; explore=`f8f1f15c`; inspirations=`2f52a0ce`, `62a17803`

## Why this mutation
The factor suffers from high style correlation and excessive turnover, indicating it captures momentum noise. By replacing the price-momentum component with an Amihud-style liquid-market-impact metric and smoothing with a long-horizon decay, we improve signal persistence (decay horizon) and reduce style crowding (style_max_corr).

## Insights used
- strategy_mutation: harmful: high
- turnover_regularization: fragile: medium
- mechanism_exploration: neutral: high

## Concrete changes from the parent
1. **Replace price momentum with a liquidity-aware microstructure friction metric (Amihud-style impact).** — Moving away from simple price-momentum reduces style_max_corr (momentum cloning) and introduces a structural liquidity anomaly that is less correlated with popular momentum factors.
2. **Apply a longer-term (60-bar) decay-weighted smoothing to the raw signal.** — High turnover drives the signal_turnover_ann penalty; smoothing the signal reduces churn and stabilizes ranks, directly addressing the turnover regularizer.

