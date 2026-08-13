# Factor `5e0d4de5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1ed12cfa`; explore=`d815960c`; inspirations=`7cc5d109`, `5537adcb`

## Why this mutation
I am introducing a non-linear interaction using a tanh-saturated signal to stabilize the risk-adjusted returns, as indicated by the poor Martin recency. I am also increasing the Parkinson volatility dampener window to 60 days to align with the liquidity normalization window, reducing churn and improving signal persistence.

## Insights used
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][fragile][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Introduced a tanh-based non-linear saturation for the raw signal to dampen extreme responses.** — This maps extreme signal values into a bounded range, reducing the impact of outliers on the rank calculation and improving the consistency of performance during volatile periods.
2. **Synchronized the Parkinson volatility dampener window with the liquidity normalization window (60-day to 120-day alignment).** — Aligning time-scales for structural features prevents temporal mismatch, reducing idiosyncratic noise and improving factor stability.

