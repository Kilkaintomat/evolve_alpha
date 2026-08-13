# Factor `64d429af` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`39977272`; explore=`781a1748`; inspirations=`3f6bbff0`, `4b0b170b`

## Why this mutation
I am addressing the identified high-turnover fragility by extending smoothing windows and introducing a volume-based regime filter to improve signal quality. These changes balance the need for alpha with the constraints of minimizing operational costs, following the lineage-supported strategy of refining signal persistence.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Increased decay windows for momentum and volatility proxies from 50/30 to 120/120 days.** — Extending the smoothing windows reduces sensitivity to daily noise, which directly addresses the high turnover penalty (turnover_reg) observed in the lineage while improving signal persistence.
2. **Integrated relative volume (volume/median(volume, 60)) as a conditioning factor for price divergence.** — Scaling by relative volume filters for microstructure events that possess institutional conviction, reducing the impact of liquidity-starved price fluctuations and improving RankIC.
3. **Replaced the daily FX volatility filter with a median-based regime filter.** — A median-based filter is less reactive to transient macro spikes than a standard deviation measure, providing a more stable regime-switching mechanism and improving the Martin ratio.

