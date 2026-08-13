# Factor `6c175a47` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8f4fdf29`; explore=`ca907563`; inspirations=`6ec6ba8e`, `62f7ecfb`

## Why this mutation
I am introducing a non-linear volatility penalty using SIGNEDPOWER to better discriminate against high-risk lottery stocks, while simultaneously refining the regime-mask to be less sensitive by using a wider 120-day lookback window. This addresses the high drawdown (mdd) and recency-weighted Martin ratio issues by forcing a more selective, regime-aware participation without falling into the trap of over-smoothing.

## Insights used
- strategy_mutation[beneficial][high]
- strategy_mutation[fragile][high]
- strategy_mutation[beneficial][medium]

## Concrete changes from the parent
1. **Replaced linear volatility scaling with a non-linear regime-aware penalty using SIGNEDPOWER.** — Linear scaling often fails to aggressively penalize extreme volatility regimes. By using SIGNEDPOWER, we enforce a harsher impact on the extreme tail of high-volatility, low-quality stocks, effectively suppressing lottery-like behavior that degrades Martin_recency.
2. **Expanded the regime mask lookback window from 60 to 120 days and refined the threshold.** — The previous 60-day window was too sensitive to short-term market churn, causing erratic participation. A 120-day window provides a more stable context to gauge current market stress, preventing premature signal flip-flopping.

