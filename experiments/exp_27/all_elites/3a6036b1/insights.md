# Factor `3a6036b1` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`c2d51213`; explore=`a8cfd831`; inspirations=`a85a3af2`, `da8195dc`

## Why this mutation
This factor replaces simplistic volume-only signals with a multi-component microstructure mechanism (VWAP-close divergence and relative volatility). By integrating liquidity-normalized price-volume interaction and macro-regime filtering, the model moves away from the failing pure-volume approaches identified in the lineage.

## Insights used
- Replace the indicator function (v * sign(ret)) with a range-based vol metric like Parkinson volatility or relative high-low distance, which captures institutional 'footprints' without relying on raw volume spikes.
- Incorporate 'turnover / median(turnover, 60)' to penalize names with transient volume spikes that often distort simple flow-based factors, improving stability.
- Introduce a macro-condition (e.g., USDRUB trend) to flip the signal sign in regime-dependent environments.

## Concrete changes from the parent
1. **Implemented VWAP-to-close divergence normalized by intraday price range to identify institutional footprint.** — VWAP-close divergence captures intraday liquidity pressure. Normalizing by range (high-low) accounts for volatility regimes, making the signal robust across different market conditions.
2. **Added liquidity stability weighting using 60-day turnover ratio.** — Dividing by trailing median turnover mitigates the impact of transient volume spikes, focusing the factor on names with sustained liquidity.
3. **Integrated macro-regime sign flipping based on USDRUB trends.** — Conditioning the factor signal on macro-context allows it to adapt to regime-dependent behavior, improving the RankIC in beta-residualized contexts.

