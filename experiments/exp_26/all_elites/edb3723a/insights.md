# Factor `edb3723a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a131d2f8`; explore=`73319f37`; inspirations=`1ed12cfa`, `f28c236a`

## Why this mutation
I am modifying the overnight gap mechanism to be more robust by incorporating volatility-scaling and a decay-weighted trend signal, addressing the decay-horizon issue and high turnover from the lineage. This approach synthesizes the structural microstructure focus with a volatility-aware normalization to improve signal consistency.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][fragile][medium]
- [mechanism_exploration][beneficial][high]

## Concrete changes from the parent
1. **Replaced the static 20-period EMA with a decay-weighted gap signal coupled with a relative volatility scaler.** — Shortening the decay window improves responsiveness to transient liquidity shocks, while normalizing by a volatility proxy reduces the impact of regimes where wide spreads are driven by volatility rather than true illiquidity.
2. **Incorporated an intraday residual component (open-to-close return) as a balancing term.** — Balancing the overnight gap with the subsequent intraday move filters out mean-reverting noise, focusing on genuine directional gaps that persist into the trading day.

