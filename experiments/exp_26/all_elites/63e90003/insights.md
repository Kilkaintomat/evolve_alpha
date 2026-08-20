# Factor `63e90003` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ac75f69c`; explore=`67ba5569`; inspirations=`b299648b`, `2fa69210`

## Why this mutation
I am introducing a macro-regime conditioning mechanism using USDRUB trends to diversify style exposure, while simultaneously shortening the primary momentum lookback to capture more recent information, addressing the high style correlation and the need for improved recency performance.

## Insights used
- style_diversification
- parameter_tuning
- microstructure_exploration

## Concrete changes from the parent
1. **Integrated an FX regime-based macro gate using USDRUB trend normalization to condition the signal strength.** — This mechanism anchors the signal to prevailing macro-regimes, helping to differentiate the factor from saturated simple momentum styles and improving style_max_corr.
2. **Transitioned from a long 250-day decay momentum to a hybrid 60-day/120-day trend component.** — Reducing lookback sensitivity allows the strategy to capture faster information diffusion and improves rank_icir_recency, which was lagging in the parent strategy.

