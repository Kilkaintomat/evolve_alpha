# Factor `0905558f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`94803f99`; explore=`cb5b8da5`; inspirations=`5eb7173a`, `948e0aa8`

## Why this mutation
I am introducing a liquidity-aware gating mechanism and refining the momentum persistence to address signal churn and consistency. By integrating an Amihud-based liquidity dampener and extending trend smoothing, I aim to lower turnover while preserving the alpha signal's directional integrity.

## Insights used
- strategy_mutation [beneficial] [high]: Turnover is high (signal_turnover_ann: 137.6). The current rank autocorrelation 0.727 is too low for a momentum-based strategy. Increase the DECAYLINEAR windows for trend components to reduce churn.
- strategy_mutation [beneficial] [medium]: Parkinson volatility gating is effective but simple. Complement it with a liquidity-based gate (Amihud measure) to ensure the factor prioritizes names where the 3bp execution cost is accurately reflected.

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity filter to dynamically dampen signals in illiquid names.** — Illiquid names frequently experience higher slippage, which harms net PnL in a 3bp fee environment. By scaling the factor by 1/(1+Rank(Amihud)), we prioritize efficient execution, reducing turnover in names that are costly to trade.
2. **Increased the DECAYLINEAR trend window from 180 to 240 days and applied stronger smoothing.** — Extending the trend horizon reduces sensitivity to daily market noise (churn), which has been a consistent drag on the fitness metric across generations. This encourages lower turnover and improves signal autocorrelation.

