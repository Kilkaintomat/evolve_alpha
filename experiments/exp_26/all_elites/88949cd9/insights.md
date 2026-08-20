# Factor `88949cd9` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`55476013`; explore=`ac2d905b`; inspirations=`524e89a1`, `e345e756`

## Why this mutation
The factor replaces rigid, price-based momentum with a dual-mechanism approach: VWAP pressure (liquidity signal) combined with overnight gap behavior to mitigate style crowding and improve reactivity. By moving away from static 30-day slopes toward microstructure-based indicators, the mechanism targets the identified high-correlation and high-persistence failure modes.

## Insights used
- The current factor is a high-correlation momentum clone (style_max_corr=0.964). It needs to move away from pure price-slope mechanisms to avoid clone rejection and improve library diversity.
- Factor relies on price trends. Introduce volume-price interplay (e.g., VWAP pressure: close vs vwap) to capture liquidity-based signals which are currently underexplored relative to price-only momentum.
- Factor persistence is too high (autocorr 0.995). Introduce a shorter-term component, such as an overnight/intraday gap decomposition, to boost signal responsiveness without incurring excessive turnover costs.

## Concrete changes from the parent
1. **Implemented a dual-component signal combining VWAP pressure (Close / VWAP - 1) with an overnight gap strength (Open / Close_prev - 1).** — Combining two distinct microstructure anomalies (liquidity pressure and gap-filling tendency) reduces reliance on pure price-slope momentum, lowering style correlation and improving information quality.
2. **Normalized components using ZSCORE to ensure consistent contribution across diverse market regimes.** — Z-scoring ensures that assets with different price levels or volatilities contribute to the ranking based on relative deviation, preventing high-priced stocks from dominating the signal.

