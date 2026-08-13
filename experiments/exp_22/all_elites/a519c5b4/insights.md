# Factor `a519c5b4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cc7bf032`; explore=`63e56bc4`; inspirations=`a71762e7`, `3df4fd32`

## Why this mutation
I am combining the robust momentum signal of Parent 1 with a volatility-normalized microstructure reversal signal to reduce style correlation while maintaining signal persistence. By replacing the high-churn reversal approach with a decay-weighed composite, I explicitly aim to lower the signal turnover and improve the risk-adjusted returns observed in recent lineages.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][medium]
- [signal_tuning][beneficial][high]

## Concrete changes from the parent
1. **Constructed a multi-horizon alpha factor by blending 30-bar momentum with a volatility-normalized VWAP/Close divergence.** — Blending long-term momentum with short-term microstructure divergence balances the signal decay (reducing turnover) while breaking style correlation with pure momentum strategies.
2. **Added dynamic volatility normalization using 60-day trailing standard deviation to scale signals.** — Replacing binary up-day logic with continuous volatility-scaled signals improves risk-adjusted consistency (Martin ratio) across market regimes.

