# Factor `d0a9e8fa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6bc9d324`; explore=`86a39344`; inspirations=`2688ab59`, `b31f4a38`

## Why this mutation
The current factor suffers from high turnover and style crowding due to linear drift components. I am introducing a non-linear microstructure component using overnight vs intraday return decomposition and a SIGNEDPOWER transformation to heighten sensitivity to idiosyncratic residual trends, aimed at improving tail performance for the beta-neutral book.

## Insights used
- [new_mechanism][beneficial][high]
- [threshold_tuning][fragile][low]
- [turnover_reduction][harmful][high]

## Concrete changes from the parent
1. **Decomposed returns into overnight (open/prev_close) and intraday (close/open) components to capture distinct information regimes.** — Separating overnight gap behavior from intraday drift provides more granular signal components, reducing noise present in simple close-to-close returns.
2. **Applied a non-linear SIGNEDPOWER transformation (power=2.0) to the liquidity-drift component.** — Non-linear scaling emphasizes extreme residual moves, helping the ranking distinguish between noise and significant idiosyncratic momentum.
3. **Increased the DECAYLINEAR smoothing window to 40 bars.** — Extending the window reduces signal churn and turnover, lowering the turnover regularizer penalty and improving overall Martin ratio stability.

