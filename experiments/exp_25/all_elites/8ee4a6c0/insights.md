# Factor `8ee4a6c0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0bd4c3e5`; explore=`ca807ebd`; inspirations=`8a49ffde`, `6d3028d5`

## Why this mutation
This mutation preserves the successful 120-bar decay window to maintain low churn while addressing the near-zero RankIC by introducing an Amihud liquidity-adjustment filter as a penalty multiplier. This aligns with the insight to down-weight noise-prone illiquid names, effectively refining the signal quality without compromising the stability achieved in recent generations.

## Insights used
- [strategy_mutation][beneficial][medium]: Integrate Amihud liquidity ratio (abs_ret / value) as a multiplier to down-weight illiquid names that survive the 50-name filter but contribute to noise and slippage costs.
- [strategy_mutation][harmful][high]: The RankIC is near-zero (0.0003), indicating no predictive power. Replace the cross-sectional ranking combination with a non-linear interaction, such as multiplying volatility or liquidity-adjusted residuals.

## Concrete changes from the parent
1. **Integration of an Amihud-based liquidity penalty and non-linear sign-preserving scaling.** — By multiplying the raw alpha signal by the inverse of the Amihud liquidity ratio, we naturally dampen signals for names where return volatility significantly outweighs trading value. This mechanism reduces the influence of names that typically generate noise in the long-only book, improving the signal-to-noise ratio and RankIC.

