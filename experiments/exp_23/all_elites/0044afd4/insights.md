# Factor `0044afd4` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a872e1c4`; explore=`9115298b`; inspirations=`da5d1f4b`, `52e7dc4c`

## Why this mutation
The current factor is too slow and exhibits high turnover, struggling with Martin ratio and drawdown metrics. I am shifting the mechanism away from pure momentum towards a volume-price divergence logic (VWAP acceleration) and replacing the rigid Parkinson regime gate with a more responsive 5-day realized volatility adjustment to improve stability.

## Insights used
- turnover_optimization
- risk_management
- alpha_innovation

## Concrete changes from the parent
1. **Replaced momentum-based logic with volume-weighted price acceleration (VWAP-price divergence).** — By comparing the VWAP move relative to the close price, we detect institutional accumulation patterns that are less saturated than traditional momentum, reducing style correlation.
2. **Implemented a 5-day realized volatility adjustment as a replacement for the Parkinson-based regime gate.** — The 5-day window is more responsive to sudden regime shifts, directly addressing the poor Martin ratio and high MDD observed in the current version.

