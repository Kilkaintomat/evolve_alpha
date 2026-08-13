# Factor `9c5e5dcc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61e7879c`; explore=`0eeca88f`; inspirations=`791e5f0d`, `2027f066`

## Why this mutation
The program suffers from high turnover due to the 252-day DECAYLINEAR smoothing. By introducing a more responsive Parkinson range volatility scaling and a shorter 60-day smoothing window, we aim to reduce churn while improving signal quality in recent regimes.

## Insights used
- turnover_reduction
- volatility_scaling
- strategy_mutation

## Concrete changes from the parent
1. **Replaced the rigid EMA volatility scaler with a Parkinson range volatility metric.** — Parkinson range volatility uses daily High and Low prices, providing a more robust and responsive measure than simple EMA of absolute returns, which helps in better scaling the signal during different volatility regimes.
2. **Reduced the DECAYLINEAR smoothing window from 252 to 60 days.** — High annual turnover (115x) was significantly penalizing fitness; a shorter window forces faster adaptation and reduces the regularizer drag, improving the recency-weighted RankICIR.

