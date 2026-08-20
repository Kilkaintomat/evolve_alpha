# Factor `d5fe04cf` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`613ded6d`; explore=`1d67e6ca`; inspirations=`04060a15`, `15127cf0`

## Why this mutation
The previous signal suffered from extreme rank autocorrelation and short-term noise, failing to capture meaningful microstructure alpha. I am re-centering the mechanism on the interaction between overnight gaps and intraday momentum, while stabilizing the regime conditioning and volatility scaling to improve RankICIR and reduce signal churn.

## Insights used
- [new_mechanism][beneficial][high]
- [strategy_mutation][harmful][high]
- [information_decay][harmful][high]

## Concrete changes from the parent
1. **Implemented a dual-component microstructure signal combining overnight gap sentiment and intraday return persistence, modulated by a 20-day market-return trend.** — Separating overnight and intraday alpha components allows the factor to capture distinct microstructure drivers, while replacing a noisy 5-day regime mask with a 20-day trend stabilizes the macro context.
2. **Increased signal smoothing from 60-bar EMA to 120-bar DECAYLINEAR to reduce rank churn and optimize the turnover regularizer penalty.** — The previous turnover regularizer penalty was too high due to fast signal churn; extending the decay horizon aligns the signal with more persistent institutional rebalancing patterns.

