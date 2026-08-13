# Factor `9005e974` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`fc1ad6c8`; explore=`11cc7b8d`; inspirations=`ef50d377`, `f45918e1`

## Why this mutation
Acting on the beneficial strategy_mutation insight, I am reducing the signal smoothing window and damping the excessive turnover. By rebalancing the momentum, reversal, and microstructure components towards a more stable regime-aware weighting, I expect to improve both signal responsiveness and long-term consistency.

## Insights used
- strategy_mutation
- indicator_tuning

## Concrete changes from the parent
1. **Reduced decay and rolling windows from 120 bars to 60/40 bars.** — High turnover and low autocorrelation currently penalize the factor; reducing the lookback window increases signal responsiveness, allowing the model to capture trends faster and improve recency-weighted RankIC.
2. **Replaced the 120-bar Parkinson volatility scaler with a 60-bar standard deviation volatility normalization.** — The Parkinson range was identified as too aggressive and noise-prone for this signal; standard deviation provides a smoother, more robust volatility estimate that better dampens exposure in low-conviction regimes.

