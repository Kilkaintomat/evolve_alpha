# Factor `3fcd40dc` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`da075b88`; explore=`4a5feb5b`; inspirations=`2b706ae9`, `c8ca4281`

## Why this mutation
I integrated a risk-adjusted overnight-gap reversal mechanism into the existing momentum-conviction framework to address low Martin recency. By shortening the volatility scaling window and adding an overnight-reversal component, the factor gains responsiveness to local volatility regimes while reducing structural churn.

## Insights used
- turnover_reduction
- strategy_mutation
- parameter_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Introduced an overnight-gap reversal component (negative sign on overnight returns) to complement the existing intraday momentum-conviction logic.** — Overnight gaps frequently mean-revert during intraday sessions; adding this creates a negative-correlation hedge that improves the factor's information ratio and helps diversify away from pure trend-following.
2. **Reduced the volatility scaling window from 252 days to 60 days to better adapt to local volatility regimes.** — A 252-day lookback is too static to adapt to sudden changes in market volatility; a 60-day window improves the factor's responsiveness, which directly supports the goal of boosting Martin recency.
3. **Augmented liquidity conditioning with a median daily turnover gate to prioritize the most liquid 30 names.** — By explicitly filtering for the most liquid names, we reduce execution slippage and ensure the factor's signals are truly actionable, which lowers turnover costs and improves net fitness.

