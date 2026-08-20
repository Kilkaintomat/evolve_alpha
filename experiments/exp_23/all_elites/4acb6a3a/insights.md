# Factor `4acb6a3a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`11cc7b8d`; explore=`2bee9ca4`; inspirations=`ef50d377`, `5cd0358a`

## Why this mutation
I am addressing the high turnover and instability by introducing a long-window EMA to smooth the final signal, which will directly reduce the turnover penalty.  Simultaneously, I am incorporating a volatility-of-volatility (vol-of-vol) scaler based on 60-day returns to dampen signal exposure during market stress, improving the Martin ratio and risk-adjusted return.

## Insights used
- [turnover_reduction][harmful][high]
- [performance_gap][fragile][high]

## Concrete changes from the parent
1. **Applied an EMA smoothing to the final combined signal to reduce churn.** — High turnover (282.7) was significantly penalizing fitness; a 20-bar EMA provides sufficient smoothing to lower signal noise without overly lagging the alpha generation.
2. **Added a vol-of-vol scaler using a 60-day rolling standard deviation of returns.** — The poor Martin ratio indicated a failure to manage drawdown; scaling by realized volatility reduces signal size when market regime uncertainty is high, protecting the book.

