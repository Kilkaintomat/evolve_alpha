# Factor `4ed3984a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e01d99ff`; explore=`f0a0d89a`; inspirations=`88afc093`, `57160801`

## Why this mutation
I am shifting the mechanism from a high-turnover RSI-style return ratio toward a liquidity-conditioned, macro-tilted momentum model. By incorporating USDRUB trend interactions and using volume-weighted volatility normalization, I aim to lower style correlation and stabilize rank turnover.

## Insights used
- [turnover_optimization]
- [mechanism_design]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced the RSI-style ratio with an interaction between idiosyncratic returns, macro trends, and liquidity-weighted volatility.** — Moving away from simple return ratios reduces noise and style crowding; incorporating macro-conditioning (USDRUB) and liquidity-scaling creates a more robust, less redundant alpha mechanism.
2. **Added EMA-based smoothing to rank signals.** — Signal smoothing is essential to address the identified high turnover and rank volatility, stabilizing the factor's autocorrelation.

