# Factor `19db83bc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2b49ef61`; explore=`368f35e9`; inspirations=`d54947c2`, `f1c36003`

## Why this mutation
The current factor relies on simple linear combinations of liquidity and beta-residual returns, which are prone to style crowding (high style_max_corr). By introducing a non-linear interaction with volatility-of-volatility (Parkinson range vol ratio) and a macro-contextual filter (USDRUB trend), we diversify the alpha mechanism while addressing the Martin ratio and drawdown issues.

## Insights used
- strategy_mutation
- mechanism_expansion
- drawdown_reduction

## Concrete changes from the parent
1. **Integrated a non-linear cross-sectional interaction between idiosyncratic returns and volatility-of-volatility, specifically using the ratio of short-term to long-term Parkinson range volatility.** — This interaction filters out lottery-like stocks and high-noise regimes where mean reversion (reversal signals) typically breaks down, directly addressing the poor Martin ratio and high MDD observed in the parent.
2. **Added a macro-conditioning multiplicative factor based on the 60-day EMA trend of USDRUB.** — This anchors the factor to ruble-denominated liquidity flows, diversifying the mechanism away from pure idiosyncratic price-action and reducing style correlation with canonical momentum/reversal clones.

