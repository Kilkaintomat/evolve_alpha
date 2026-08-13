# Factor `d5711b54` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`691f2b36`; explore=`e1fdc0ed`; inspirations=`06c098c4`, `19f9d0d6`

## Why this mutation
The prior signal suffered from high turnover and style crowding. This mutation introduces a non-linear liquidity-momentum interaction and an overnight gap component to diversify the alpha source and improve signal persistence.

## Insights used
- [turnover_reduction][harmful][high]
- [mechanism_expansion][beneficial][high]
- [cross_sectional_logic][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an overnight gap component (Open/Close vs Close_prev/Close) to decompose intraday from overnight sentiment.** — Overnight information diffusion differs from intraday price pressure; adding this source diversifies the alpha signal and reduces dependence on pure momentum.
2. **Applied SIGNEDPOWER(x, 0.5) to the final signal before ZSCORE normalization.** — This non-linear transformation dampens the impact of extreme outliers and improves the Martin ratio by creating a more robust rank response.

