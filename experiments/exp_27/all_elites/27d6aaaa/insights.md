# Factor `27d6aaaa` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d5fe04cf`; explore=`3fd93053`; inspirations=`53f65a9c`, `60ec458c`

## Why this mutation
The prior lineage showed high signal stickiness and poor information horizon due to excessive smoothing. I am shifting the mechanism towards a cross-sectional lead-lag signal using lagged price-velocity and turnover-conditioned returns to capture microstructure frictions, while using a shorter, responsive smoothing window.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_change][rigid][high]
- [mechanism_change][fragile][medium]

## Concrete changes from the parent
1. **Replaced aggressive 120-period decay smoothing with a 10-period decay and added a volume-turnover filter to differentiate microstructure signals from volatility.** — High smoothing (120 bars) was destroying the predictive information horizon (ic_decay_horizon_raw=1.0). Reducing the smoothing window preserves short-term alpha alpha, while the turnover-conditioned returns help isolate microstructure frictions from general volatility.
2. **Implemented a cross-sectional lead-lag mechanism by regressing returns against lagged market moves, flipped to address the negative RankIC.** — Directly addressing the negative t-stat and RankIC by inverting the signal direction, as the current microstructure-regime interaction was found to be statistically inverted.

