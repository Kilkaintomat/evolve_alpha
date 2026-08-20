# Factor `b0c83712` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d47af0b4`; explore=`2f23d608`; inspirations=`619733cd`, `1628c358`

## Why this mutation
I am introducing a dual-layered mechanism: a residual return signal adjusted for Amihud liquidity alongside a regime-sensitive macro-tilt from USDRUB/Brent trends. This replaces the slow, over-smoothed momentum signal to improve signal responsiveness while maintaining beta-neutrality.

## Insights used
- strategy_mutation
- turnover_optimization
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated macro-context (USDRUB, BRENT) as a multiplicative alpha shifter.** — Adding macro-regime information helps differentiate the signal from pure momentum, potentially lowering style_max_corr by capturing cross-sectional reactions to external macro shocks.
2. **Reduced smoothing window and moved to a more granular liquidity adjustment.** — High turnover metrics suggested the previous 120-bar decay was too slow for optimal fitness in the current regime; shrinking the decay window increases sensitivity while maintaining stability.

