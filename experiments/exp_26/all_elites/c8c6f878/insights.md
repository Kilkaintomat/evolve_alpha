# Factor `c8c6f878` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2b706ae9`; explore=`5b5f76b2`; inspirations=`a1ae36e8`, `43ac2145`

## Why this mutation
This mutation preserves the microstructure VWAP-pressure mechanism which has shown strong beta-neutral performance, while addressing high turnover and recency issues. By increasing the smoothing window to 45 days and introducing a more robust liquidity filter (Adv120), we aim to reduce churn and improve signal consistency over time.

## Insights used
- turnover_optimization
- threshold_tuning
- mechanism_refinement

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 15 to 45 days.** — High turnover (65.6) was penalizing the fitness significantly; a longer decay window enforces a slower, more persistent signal that reduces execution costs while maintaining structural information.
2. **Replaced the 60-bar ADV denominator with a 120-bar rolling ADV for liquidity normalization.** — A longer window for the ADV denominator filters out short-term transient volume spikes, better isolating structural liquidity patterns which should stabilize the signal cross-sectionally.
3. **Incorporated a volatility-decayed rank integration by applying ZSCORE and RANK at the final step.** — This ensures the composite alpha is cross-sectionally centered and bounded, improving compatibility with the B2 beta-neutral projection and reducing the impact of extreme outliers.

