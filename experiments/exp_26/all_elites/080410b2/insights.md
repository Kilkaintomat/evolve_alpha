# Factor `080410b2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`217c065a`; explore=`98b74041`; inspirations=`e0487a5c`, `455ac800`

## Why this mutation
Stabilized the trend component by reducing the window from 252 to 180 to enhance information decay while introducing Amihud-adjusted liquidity weighting. This reduces turnover and improves cross-sectional stability by curbing signals in illiquid, high-spread names.

## Insights used
- turnover_reduction
- feature_engineering

## Concrete changes from the parent
1. **Replaced the static 252-day trend decay with a 180-day window and added an Amihud liquidity penalty.** — Shortening the trend window captures more recent information drift, while the liquidity penalty prevents the signal from chasing illiquid, high-spread names, which decreases overall signal churn and improves rank_icir.
2. **Dynamic weight normalization for sub-components using rolling inverse volatility.** — Replacing static weights with rolling inverse-volatility scaling ensures that less noisy components contribute more to the signal synthesis, leading to higher signal-to-noise ratios.

