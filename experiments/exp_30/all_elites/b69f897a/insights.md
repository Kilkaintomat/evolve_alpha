# Factor `b69f897a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b65b2140`; explore=`f4527a45`; inspirations=`d0adbe5d`, `8dafca62`

## Why this mutation
This model synthesizes the high-momentum persistence found in successful agents with an intraday gap-reversal mechanism and liquidity conditioning. By shifting the lookback period and incorporating volume-based normalization, the design stabilizes turnover while maintaining exposure to idiosyncratic alpha regimes.

## Insights used
- strategy_mutation
- mechanism_design
- policy_bias_optimization
- new_mechanism

## Concrete changes from the parent
1. **Implemented intraday liquidity-based normalization using volume turnover ratios and extended the lookback window to 60 bars.** — Extending the lookback window from 10 to 60 bars significantly reduces signal churn (improving factor_autocorr_raw), while volume normalization ensures the alpha is not skewed by low-liquidity price spikes.
2. **Combined beta-neutral idiosyncratic returns with an overnight gap-reversal component using a ZSCORE-weighted approach.** — Replacing static subtraction with a ZSCORE-weighted combination balances the fast reversal signal with the persistent momentum term, diversifying the alpha beyond simple price levels.

