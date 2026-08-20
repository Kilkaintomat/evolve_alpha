# Factor `358039ab` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`406b48cc`; explore=`2e2bb80a`; inspirations=`d5fe04cf`, `3fd93053`

## Why this mutation
The current factor suffers from high turnover and style-redundancy due to its reliance on price-based residual momentum. I am introducing an OBV-style volume-price interaction mechanism conditioned by the USDRUB trend to capture liquidity-driven microstructure, while lengthening the decay window to satisfy the turnover constraint.

## Insights used
- turnover_optimization
- new_mechanism
- policy_bias

## Concrete changes from the parent
1. **Replaced price-based residual momentum with an OBV-style volume-price flow indicator.** — Direct return-based signals are saturated. By using the cross-sectional interaction of volume and price changes, we capture liquidity-driven microstructure alpha that is independent of existing style anchors.
2. **Increased the DECAYLINEAR smoothing window from 30 to 90 bars.** — This directly addresses the high turnover penalty (turnover 18.3) by forcing the signal to be more persistent, targeting the low-churn regime required to improve the Martin ratio.
3. **Applied macro-trend conditioning via USDRUB trend modulation using a longer 90-bar window.** — This filters the signal by macro regimes, reducing style correlation and ensuring the factor exploits structural patterns rather than idiosyncratic noise.

