# Factor `ab6985d3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b835550b`; explore=`bc75f191`; inspirations=`d943fb69`, `a4be2591`

## Why this mutation
This mutation preserves the microstructure-aware foundation of Parent 2 while addressing the identified weaknesses in turnover control and style correlation. By incorporating a macro-conditioned regime filter and extending the smoothing horizon, the factor better adapts to market shifts and reduces the churn that previously penalized fitness.

## Insights used
- The signal has high annual turnover (54.9) leading to a large fitness drag. Increase the DECAYLINEAR window from 40 to 120+ to reduce churn and stabilize the ranking.
- Style correlation (0.716) is high, indicating the factor is essentially a reversal clone. Shift the mechanism to incorporate macro-conditioned tilts (e.g., USDRUB beta) to improve uniqueness.

## Concrete changes from the parent
1. **Increased signal smoothing horizon and introduced macro-conditioned regime filtering.** — Expanding the DECAYLINEAR horizon significantly reduces daily churn and aligns the signal with longer-term structural anomalies, while the macro-filter dampens noisy activity during periods of high FX volatility, improving the signal-to-noise ratio.

