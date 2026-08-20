# Factor `623b3342` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`557e9a8c`; explore=`f26cad8d`; inspirations=`9678f328`, `b7a60a2a`

## Why this mutation
The current factor suffers from style crowding and poor Martin ratio due to its over-reliance on a static 20-day EMA and a rigid microstructure weight. By introducing a dynamic liquidity interaction between Amihud shocks and price-volume divergence, and replacing the rigid 20-day EMA with a more responsive 10-day filter, we aim to improve recency-weighted metrics and reduce the style_max_corr while maintaining signal quality.

## Insights used
- strategy_mutation[beneficial][medium]
- mechanism_expansion[fragile][high]
- strategy_mutation[beneficial][high]

## Concrete changes from the parent
1. **Introduced an additive interaction between liquidity-constrained Amihud shocks and VWAP divergence.** — Previous versions multiplied gating terms, which dampened alpha too heavily. Adding the components allows the microstructure signal to maintain strength while the liquidity shock dynamically tilts the cross-section toward more robust names.
2. **Adjusted signal smoothing from a 20-day EMA to a 10-day EMA window.** — Improving the signal responsiveness aligns with the need for better recency-weighted IC metrics and helps the factor adapt faster to regime shifts, addressing the poor Martin ratio observed in recent generations.

