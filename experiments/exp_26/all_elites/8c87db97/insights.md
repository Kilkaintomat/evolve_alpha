# Factor `8c87db97` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`79743b89`; explore=`742c3cb6`; inspirations=`716cb3e1`, `003bceab`

## Why this mutation
The mutation introduces a volume-weighted Amihud liquidity metric to capture structural microstructure alpha, complementing the existing momentum and reversion signals. By replacing the rigid Parkinson volatility gate with a smoother ATR-based volatility dampener, we improve rank stability and reduce turnover, addressing the identified turnover and Martin recency weaknesses.

## Insights used
- turnover_reduction
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a volume-weighted Amihud liquidity ratio to capture microstructure-driven price impact, replacing redundant volatility gates.** — Adding a liquidity-based anomaly exploits the non-momentum edge as suggested by the low style correlation and provides a more structural signal than simple price reversal.
2. **Switched from a squared Parkinson volatility rank to an ATR-based volatility dampener (High-Low / Close range).** — The Parkinson squared gate was too rigid and caused excessive churn. An ATR-based approach provides a smoother, regime-adaptive filter that improves consistency in volatile periods.

