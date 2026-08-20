# Factor `764e028f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e782f9d8`; explore=`d7afff91`; inspirations=`cf1fd631`, `c27e1168`

## Why this mutation
I am replacing the high-turnover trend signal with a more robust composite that uses macro-conditioned trend persistence and a more efficient microstructure liquidity filter. By incorporating regime-aware macro-tilts and replacing the fragile raw reversal with a smooth decaying liquidity-spread, I address both the high turnover and the poor Sharpe of the exploration ancestor.

## Insights used
- strategy_mutation: The signal currently uses an additive combination of 30d trend linearity and a 5d reversal. The low IC and poor Sharpe suggest these components conflict; introduce a nonlinearity using SIGNEDPOWER or EXP.
- threshold_tuning: Factor turnover (122.0) is too high given the fitness regularizer (0.305). Increase the lookback window for the reversal component from 5 bars to 10 or 21 to reduce churn.
- policy_bias: Linearity (RSQUARE_T) captures broad trends but misses regime changes. Add a macro-condition using USDRUB or BRENT returns to gate the trend-following logic and improve the RankIC.

## Concrete changes from the parent
1. **Implemented a regime-gated trend mechanism by scaling residual momentum with the USDRUB trend.** — This ties price trends to macro-context, preventing the factor from chasing momentum during adverse regime shifts in the ruble, which improves IC stability.
2. **Replaced high-churn reversal with a liquidity-aware microstructure component (Amihud).** — Amihud captures distress better than simple price reversals and reduces signal turnover by filtering for high-quality price discovery, addressing the high-turnover penalty.

