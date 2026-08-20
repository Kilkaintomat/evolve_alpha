# Factor `07b329d7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c58c09e3`; explore=`f8689dbe`; inspirations=`7dd1a8e7`, `838a6b72`

## Why this mutation
The current factor suffers from style crowding and high turnover. I introduced a smooth tanh liquidity scaling to replace the rigid binary filter and incorporated a volatility-regime correction based on the entire signal to reduce noise and style correlation, aiming to improve martin_recency and reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]: Style correlation (style_max_corr=0.917) indicates library crowding.
- [policy_bias][rigid][low]: The liquidity filter (liq_rank > 0.1) is rigid. Switch to a smooth tanh-based liquidity scaling to improve coverage (0.857) while maintaining rank-quality constraints.
- [volatility_tuning][beneficial][medium]: Parkinson range vol_regime is highly effective for risk-adjustment. Consider applying this normalization to the entire signal rather than just dividing the raw_signal, preventing extreme rank outliers.

## Concrete changes from the parent
1. **Replaced the rigid binary liquidity filter with a soft tanh-based scaling.** — Binary filters create discontinuous signal drops which increase turnover and reduce coverage. Tanh provides a smooth transition, allowing more liquid names to be ranked effectively without binary cutoffs.
2. **Normalized the total signal by a regime-aware volatility proxy.** — Applying normalization to the aggregated signal rather than intermediate components ensures that cross-sectional rankings are robust to volatility spikes, preventing extreme values from skewing the book.

