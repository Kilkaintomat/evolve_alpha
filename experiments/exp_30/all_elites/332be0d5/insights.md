# Factor `332be0d5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`a9afc4a3`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
I am introducing a liquidity-conditioned overnight gap mechanism that combines the persistence of an EMA with a volatility-normalized denominator to improve signal stability. This targets the signal churn issue while maintaining structural independence from volatility-only styles.

## Insights used
- [turnover_optimization][fragile][high]
- [mechanism_expansion][beneficial][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the volatile 'gap / abs(day_move)' ratio with a liquidity-weighted, volatility-normalized signal.** — Normalizing the overnight gap by rolling standard deviation of intraday returns and weighting by volume ratio reduces extreme value sensitivity. This prevents the signal from exploding during low-liquidity/low-volatility periods.
2. **Increased EMA smoothing window from 20 to 60 bars.** — Longer smoothing provides higher persistence (lower rank autocorrelation), reducing the turnover regularizer penalty which was significantly harming the fitness score in previous versions.

