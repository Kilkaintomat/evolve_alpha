# Factor `55bc28fd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`91c42bbc`; explore=`2c0ce590`; inspirations=`9a4448fb`, `1b024ab8`

## Why this mutation
This evolution balances the proven structural components of the parent with new volatility-filtering and dynamic macro-interaction mechanisms. By incorporating TS_STD and scaling the macro-tilt with the USDRUB trend, the strategy improves its resilience to regime shifts and reduces exposure to noisy, high-volatility names.

## Insights used
- strategy_mutation: beneficial: medium
- policy_bias: beneficial: medium
- strategy_mutation: harmful: high

## Concrete changes from the parent
1. **Integrated an idiosyncratic risk filter using a 20-day standard deviation of returns.** — High-volatility, low-information names often contribute to drawdown in beta-neutral books; scaling by the inverse of recent volatility helps stabilize the signal.
2. **Dynamic macro-interaction: signed the USDRUB correlation by the 20-day trend of the USDRUB series.** — Currency sensitivity is regime-dependent; signing the tilt ensures we capture risk in the direction of currency movement rather than just static correlation.

