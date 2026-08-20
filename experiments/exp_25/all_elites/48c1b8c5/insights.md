# Factor `48c1b8c5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a701c9bd`; explore=`9183ca09`; inspirations=`1b347e06`, `3dbbf856`

## Why this mutation
The current mechanism is highly responsive but suffers from high signal turnover and noise. I am introducing a volatility-adjusted normalization (Parkinson range) to improve signal stability and applying a cross-sectional ZSCORE to normalize components before interaction, effectively addressing the identified rigidity and turnover issues.

## Insights used
- [turnover_optimization]
- [mechanism_design]
- [new_mechanism]

## Concrete changes from the parent
1. **Replaced raw additive pressure components with Z-score normalized components before interaction.** — Normalizing features before combination prevents dominant-scale features from masking others, ensuring the interaction term reflects true combined conviction.
2. **Incorporated Parkinson range volatility as a dynamic denominator for pressure signals.** — Volatility-based normalization suppresses noisy signals during low-liquidity periods, reducing rank churn and enhancing signal reliability.
3. **Adopted a 50-bar EMA for final signal smoothing to reduce turnover.** — Increasing the smoothing window reduces high-frequency noise and lowers the turnover regularizer penalty, directly improving fitness consistency.

