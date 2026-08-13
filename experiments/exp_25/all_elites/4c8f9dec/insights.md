# Factor `4c8f9dec` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`174630f9`; explore=`bc8dc20f`; inspirations=`8a49ffde`, `90b6f0ab`

## Why this mutation
I am applying a decay mechanism to the momentum and divergence components to reduce the excessive signal turnover (211.4) and improve fitness. By integrating a DECAYLINEAR operator and a volatility-weighted blend of signals, I aim to stabilize the ranking and improve the rank_icir_recency while preserving the strong information extraction observed in the parents.

## Insights used
- [strategy_mutation][harmful][high]: Signal turnover (211.4) is excessive, incurring heavy penalties. Reduce churn by applying a decay operator (e.g., DECAYLINEAR) to the momentum and divergence components to stabilize the ranking.
- [strategy_mutation][beneficial][high]: The divergence (c - vwap) / vwap is highly mean-reverting but high-frequency. Incorporate volume-weighting or turnover-relative scaling to better capture structural microstructure pressure instead of purely price-based residuals.
- [strategy_mutation][fragile][high]: Factor autocorrelation (0.479) is too low for a stable long-only book, leading to high transaction costs. Target an autocorrelation > 0.8 by blending the current signal with its own past values.

## Concrete changes from the parent
1. **Integrated DECAYLINEAR operators (window=60) on momentum and divergence components to slow down signal response.** — This reduces high-frequency noise and stabilizes the ranking, directly addressing the excessive turnover penalty which was the primary driver of poor fitness.
2. **Implemented volatility-based weight scaling using 1 / TS_STD for signal components.** — Volatility-based weighting prevents the most volatile (and potentially noisy) components of the factor from dominating the cross-sectional ranking, improving the stability of the signal.

