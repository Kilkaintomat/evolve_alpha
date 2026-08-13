# Factor `59d52e8c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0cdffd80`; explore=`26662550`; inspirations=`d6dca84c`, `8fefb0b8`

## Why this mutation
I am shifting the focus from high-turnover microstructure correlations to a smoother, liquidity-adjusted idiosyncratic momentum signal. This preserves the predictive intent of the volume-price interplay while using a 60-day window and DECAYLINEAR smoothing to dramatically lower turnover and improve Sharpe ratio.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_regularization][beneficial][medium]
- [mechanism_discovery][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the 6-day rank correlation with a 60-day idiosyncratic momentum signal using REGBETA.** — Moving from high-frequency microstructure correlation to a longer-term idiosyncratic residual signal reduces turnover and suppresses noise, directly addressing the low Martin recency and high turnover penalty observed in the parent.
2. **Implemented DECAYLINEAR smoothing on the final factor output.** — Applying temporal smoothing reduces factor autocorrelation and annual turnover, effectively managing the turnover regularizer and improving the long-term stability of the signal.

