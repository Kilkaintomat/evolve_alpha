# Factor `c54d702c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5dc1c0dc`; explore=`9da0a560`; inspirations=`0d26eac4`, `d0a9e8fa`

## Why this mutation
The parent program suffers from extreme turnover and low signal persistence due to volatile exponentiation and short-term windows. This mutation replaces the brittle exponentiation with a ZSCORE-weighted additive blend, increases lookback windows to capture structural rather than noise-driven anomalies, and incorporates USDRUB-conditioned macro tilts to improve regime-adaptive performance.

## Insights used
- [strategy_mutation][harmful][high]
- [information_horizon][harmful][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced brittle exponential ranking with a ZSCORE-normalized additive composite to stabilize signal distribution and reduce excessive turnover.** — Exponential rank combinations (base**expo) amplify noise and create extreme sensitivity to outliers; a ZSCORE-based sum provides a more robust and statistically stable signal.
2. **Extended lookback windows from 5-19 days to 20-60 days and introduced USDRUB macro-trend interaction.** — Longer windows filter high-frequency noise and improve signal persistence (RankIC), while macro-conditioning allows the factor to adapt to regime-specific price dynamics.

