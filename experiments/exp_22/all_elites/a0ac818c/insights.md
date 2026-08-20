# Factor `a0ac818c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a3f841dd`; explore=`27333dbc`; inspirations=`c13bf00c`, `ea750b00`

## Why this mutation
I am introducing a regime-sensitive liquidity factor (Amihud) to replace the redundant trend distance, which addresses the high style correlation and excessive turnover. By adding a macro-tilt (Brent trend) and replacing the rigid clipping with a smoother ranking transform, the factor should achieve better stability across market regimes.

## Insights used
- [strategy_mutation][beneficial][high]: The 90-day DECAYLINEAR trend is redundant with 252-day dist_to_high. Replace one with a liquidity-based factor (e.g., Amihud or turnover-ratio) to reduce style correlation (0.698).
- [strategy_mutation][beneficial][high]: Introduce a macro-conditioned tilt by multiplying signal components by recent Brent or USDRUB returns to capture regime-specific cross-sectional behaviors.
- [threshold_tuning][rigid][medium]: The clip(-2, 2) is too restrictive for ZSCORE, potentially flattening informative tails. Adjust or remove clipping to allow the cross-sectional ranking to better distinguish extreme performers.

## Concrete changes from the parent
1. **Replaced redundant trend anchor with a liquidity-based Amihud proxy.** — Using liquidity-based factors instead of redundant trend metrics reduces style correlation and aligns with identified beneficial insights regarding style_max_corr robustness.
2. **Added Brent-trend macro-tilt multiplier.** — Integrating exogenous macro signals allows the factor to adapt to broader market regimes, which helps in neutralizing performance in high-risk environments.
3. **Removed hard Z-score clipping.** — Replacing rigid clipping with standard ranking preserves the informational value of extreme cross-sectional performers, improving the factor's tail-sensitivity.

