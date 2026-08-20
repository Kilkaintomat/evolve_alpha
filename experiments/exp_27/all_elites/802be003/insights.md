# Factor `802be003` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c2d51213`; explore=`c2c04350`; inspirations=`a85a3af2`, `da8195dc`

## Why this mutation
I am replacing a noisy, high-turnover price-volume interaction with a robust VWAP-close divergence mechanism normalized by volume-weighted liquidity dynamics. This addresses the high-turnover/low-fitness issues identified in both parents while introducing macro-sensitive regime-switching based on currency trends.

## Insights used
- [mechanism_design][beneficial][high]
- [strategy_mutation][fragile][medium]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Implemented a VWAP-based divergence metric scaled by relative liquidity to capture microstructure price pressure.** — VWAP divergence captures institutional execution footprints better than raw price shifts. Normalizing by turnover stability (rolling 60-day median) prevents transient volume spikes from distorting the signal.
2. **Introduced a USDRUB-trend macro-condition to adjust the alpha factor's sign.** — Market participants on MOEX are highly sensitive to FX shifts. Multiplying the signal by the sign of the 20-day USDRUB return adapts the factor for regime-dependency, reducing beta-neutral book drawdown.

