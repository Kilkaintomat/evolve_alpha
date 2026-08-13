# Factor `dbbc7ae1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`65738401`; explore=`1606eedb`; inspirations=`09e4f087`, `2e7d0e0a`

## Why this mutation
I am introducing a refined microstructure metric (vwap_diff) to capture price pressure and reducing the aggression of the final signal smoothing to boost responsiveness. These changes directly address the identified turnover-versus-IC trade-off and signal-persistence instability noted in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Introduced a volume-weighted price pressure metric, defined as (close - vwap) / close, to capture microstructure inefficiencies.** — Direct microstructure signals often offer better RankIC than composite momentum signals; this captures intraday pressure that residual momentum filters miss.
2. **Reduced the final signal smoothing window from 40 bars to 20 bars.** — The previous 40-bar decay was too dampening, leading to high autocorrelation and missed opportunities in fast-moving market regimes; 20 bars balances responsiveness and turnover.

