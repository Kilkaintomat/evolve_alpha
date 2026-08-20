# Factor `1ee85b6c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`a9afc4a3`; inspirations=`88afc093`, `ee04f8aa`

## Why this mutation
The previous mechanism was too volatile due to a sensitive denominator. I introduced a robust volatility-normalized signal and added a volume-weighted liquidity filter to ensure that the alpha is only captured in liquid regimes, directly addressing the turnover and IC decay issues.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the volatile 'day_move.abs()' denominator with a volatility-normalized signal using a 20-bar rolling standard deviation.** — The original denominator (daily return absolute value) frequently approached zero, causing extreme signal values during quiet sessions. Using a rolling standard deviation (TS_STD) provides a more stable, time-consistent normalization, which should reduce signal churn.
2. **Introduced a liquidity-based multiplier using the ratio of current volume to its 20-bar rolling mean.** — This filters the alpha so that the signal is strongest when trading activity is elevated, ensuring that the identified mean-reversion is supported by sufficient liquidity to be executable.

