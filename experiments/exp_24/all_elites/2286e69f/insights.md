# Factor `2286e69f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`58311449`; explore=`33fdf5c3`; inspirations=`fbf06af4`, `75fb3333`

## Why this mutation
The current factor suffers from high turnover and weak IC due to additive signal noise. I am introducing an explicit Amihud liquidity risk penalty and replacing the linear regime filter with a sigmoidal threshold to stabilize market-regime responses.

## Insights used
- strategy_mutation
- turnover_optimization
- mechanism_discovery

## Concrete changes from the parent
1. **Implemented an explicit liquidity risk penalty using Amihud's ratio (abs(ret)/value) normalized by rolling median turnover.** — This addresses the low selection_pnl by punishing illiquid names that distort the book, forcing the strategy to prioritize names with robust liquidity profiles.
2. **Replaced the linear regime mask with a sigmoidal activation function using a hyperbolic tangent (tanh) on market returns.** — Linear scaling in regime filters causes unstable signal magnitudes during quiet periods; the sigmoidal mapping forces a binary-like regime switch that is more stable and robust.
3. **Applied cross-sectional RANK to all components before additive synthesis.** — Standardizing components via RANK before blending prevents features with naturally larger scales from dominating the factor, leading to a more balanced and diversified alpha signal.

