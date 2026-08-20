# Factor `23effc97` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`91deef92`; explore=`083fe757`; inspirations=`66b503d3`, `a7f41ecb`

## Why this mutation
I am introducing a non-linear price-volume interaction term to reduce style correlation and incorporating an Amihud-based liquidity filter to improve execution quality. These changes decouple the alpha from standard momentum clones while addressing the high turnover and liquidity risk highlighted in recent lineage.

## Insights used
- strategy_mutation
- feature_engineering
- parameter_tuning

## Concrete changes from the parent
1. **Introduced a non-linear price-volume interaction term to distinguish the signal from standard momentum clones.** — By incorporating a correlation between returns and volume, we capture structural market anomalies that pure momentum misses, helping lower style correlation.
2. **Replaced the short-term 20-bar Amihud measure with a 60-bar median to reduce erratic signal spikes.** — A longer window provides a more stable liquidity estimate, ensuring that the alpha is not dominated by transitory illiquidity events.
3. **Shifted to a 10-bar EMA for signal construction with negative weighting for mean reversion.** — This addresses the high turnover and slow responsiveness observed in the lineage, allowing for faster adaptation to microstructure reversals.

